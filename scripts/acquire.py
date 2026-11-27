"""Acquire only the frozen public columns; never request whole raw files."""
import hashlib
import argparse
import fcntl
import json
import math
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq
from range_probe import BoundedRangeFile

ROOT = Path(__file__).resolve().parents[1]
REVISION = '9d39570fbc36896b1bf7bc65cd556f78c490adbe'
JUDGES = [
    ('Prometheus-2-7B', 'judge_prometheus2_7b'), ('gpt-oss-20b', 'judge_gpt_oss_20b'),
    ('gpt-oss-120b', 'judge_gpt_oss_120b'), ('QwQ-32B', 'judge_qwq_32b'),
    ('Gemini-2.5-Pro', 'judge_gemini_2_5_pro'), ('GPT-5.4', 'judge_gpt_5_4'),
    ('Claude-Sonnet-4.5', 'judge_claude_large'),
]
TASKS = ['tool_selection', 'query_coverage']
COLUMNS = ['id', 'generator', 'difficulty', 'dag_type'] + [
    f'without_gt.{task}.{field}' for task in TASKS for field in ['llm_score', 'programmatic_score']]


class ProjectionFile(BoundedRangeFile):
    def __init__(self, url, size):
        super().__init__(url, size, byte_limit=8 * 1024 * 1024)
        self.lock = threading.Lock()
        self.reserved = 0
        self.disk_cache = ROOT / 'sources/range-cache' / hashlib.sha256(url.encode()).hexdigest()[:16]
        self.disk_cache.mkdir(parents=True, exist_ok=True)
        self.resolved_url = url

    def fetch_at(self, position, count):
        if count > 512 * 1024:
            parts = []
            for start in range(position, position + count, 512 * 1024):
                parts.append(self.fetch_at(start, min(512 * 1024, position + count - start)))
            return b''.join(parts)
        key = position, count
        cached_path = self.disk_cache / f'{position}-{count}.bin'
        with self.lock:
            if key in self.cache:
                return self.cache[key]
            if cached_path.exists() and cached_path.stat().st_size == count:
                self.cache[key] = cached_path.read_bytes()
                return self.cache[key]
            if self.reserved + count > self.byte_limit:
                raise ValueError('Reserved source transfer exceeds 8 MiB cap')
            self.reserved += count
        if count > 512 * 1024:
            raise ValueError('Range request exceeds 512 KiB')
        request = urllib.request.Request(self.resolved_url, headers={'Range': f'bytes={position}-{position+count-1}'})
        with urllib.request.urlopen(request, timeout=25) as response:
            if response.status != 206:
                raise ValueError(f'Range support required, got HTTP {response.status}')
            content = response.read(count + 1)
            if len(content) != count:
                raise ValueError('Unexpected range response length')
            self.resolved_url = response.geturl()
        with self.lock:
            self.cache[key] = content
            cached_path.write_bytes(content)
            self.transferred += count
            self.requests += 1
        return content

    def read(self, count=-1):
        if count < 0:
            raise ValueError('Whole-file read refused')
        count = min(count, self.size - self.position)
        if not count:
            return b''
        result = self.fetch_at(self.position, count)
        self.position += count
        return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project(info, target):
    url = info['url'].replace('refs%2Fconvert%2Fparquet', REVISION)
    source = ProjectionFile(url, info['size'])
    parquet = pq.ParquetFile(source)
    ranges = []
    for group in range(parquet.metadata.num_row_groups):
        rg = parquet.metadata.row_group(group)
        for col_index in range(rg.num_columns):
            col = rg.column(col_index)
            if col.path_in_schema in COLUMNS:
                offsets = [x for x in [col.dictionary_page_offset, col.data_page_offset] if x is not None and x >= 0]
                ranges.append((min(offsets), col.total_compressed_size))
    with ThreadPoolExecutor(max_workers=6) as executor:
        list(executor.map(lambda pair: source.fetch_at(*pair), ranges))
    table = parquet.read(columns=COLUMNS, use_threads=False)
    pq.write_table(table, target, compression='zstd')
    return {'config': info['config'], 'source_url': url, 'source_bytes': info['size'],
            'projected_rows': len(table), 'body_bytes_read': source.transferred,
            'http_range_requests': source.requests, 'projection_file': str(target.relative_to(ROOT)),
            'projection_sha256': sha(target), 'projection_bytes': target.stat().st_size}


def load_judge(path):
    rows = pq.read_table(path).to_pylist()
    values = {}
    missing = duplicates = 0
    for row in rows:
        if row['id'] is None or row['generator'] is None or row['difficulty'] is None:
            missing += 1
            continue
        key = row['id'], row['generator'], row['difficulty']
        block = row.get('without_gt') or {}
        verdict = []
        for task in TASKS:
            metric = block.get(task) or {}
            verdict.extend([metric.get('llm_score'), metric.get('programmatic_score')])
        if any(v is None or not math.isfinite(v) for v in verdict):
            missing += 1
            continue
        if key in values:
            if values[key] != verdict:
                raise ValueError(f'Conflicting duplicate key: {key}')
            duplicates += 1
        values[key] = verdict
    return values, {'source_rows': len(rows), 'complete_unique_keys': len(values),
                    'missing_or_incomplete_rows': missing, 'identical_duplicates': duplicates}


def main():
    (ROOT / 'sources/projected').mkdir(exist_ok=True)
    index_path = ROOT / 'sources/parquet-index.json'
    if not index_path.exists():
        url = 'https://datasets-server.huggingface.co/parquet?dataset=ServiceNow-AI%2FAgentJudgeBench'
        with urllib.request.urlopen(url, timeout=25) as response:
            raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError('Unexpectedly large parquet index')
        index_path.write_bytes(raw)
    index = json.loads(index_path.read_text())['parquet_files']
    ledger_path = ROOT / 'sources/projection-ledger.json'
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else []
    for name, config in JUDGES:
        target = ROOT / 'sources/projected' / f'{config}.parquet'
        record = next((r for r in ledger if r['config'] == config), None)
        if record and target.exists() and sha(target) == record['projection_sha256']:
            print(f'{name}: retained verified projection', flush=True)
            continue
        candidates = [item for item in index if item['config'] == config and item['split'] == 'train']
        if len(candidates) != 1:
            raise ValueError(f'Expected one source parquet for {config}')
        started = time.perf_counter()
        try:
            record = project(candidates[0], target)
        except Exception as error:
            attempts = ROOT / 'sources/acquisition-attempts.json'
            previous = json.loads(attempts.read_text()) if attempts.exists() else []
            previous.append({'stage': config, 'outcome': type(error).__name__,
                             'source_body_bytes_before_abort_upper_bound': 8 * 1024 * 1024,
                             'cached_ranges_retained': True, 'outcome_scoring_occurred': False})
            attempts.write_text(json.dumps(previous, indent=2) + '\n')
            raise
        ledger = [r for r in ledger if r['config'] != config] + [record]
        ledger_path.write_text(json.dumps(ledger, indent=2) + '\n')
        print(f'{name}: {record["projected_rows"]} rows, {record["body_bytes_read"]} body bytes in {time.perf_counter()-started:.1f}s', flush=True)
    maps, availability = [], {}
    for name, config in JUDGES:
        values, counts = load_judge(ROOT / 'sources/projected' / f'{config}.parquet')
        maps.append(values)
        availability[name] = counts
    common = sorted(set.intersection(*(set(values) for values in maps)))
    common = [key for key in common if key[1] != 'gpt_5_4']
    for key in common:
        if len({(values[key][1], values[key][3]) for values in maps}) != 1:
            raise ValueError(f'Programmatic reference mismatch: {key}')
    groups = sorted({key[0] for key in common}, key=lambda key: hashlib.sha256(('flavio-calmon-v1:' + key).encode()).hexdigest())
    if len(groups) < 1000:
        raise ValueError(f'Only {len(groups)} complete base ids; no silent replacement')
    selected = groups[:1000]
    splits = {group: 'train' if i < 600 else 'development' if i < 800 else 'test' for i, group in enumerate(selected)}
    derived = ROOT / 'derived'
    derived.mkdir(exist_ok=True)
    ids_path = derived / 'frozen-ids.json'
    frozen = {'selection': 'sha256(flavio-calmon-v1: + base id), first 1000', 'ids': [{'id': group, 'split': splits[group]} for group in selected]}
    if ids_path.exists() and json.loads(ids_path.read_text()) != frozen:
        raise ValueError('Refusing to replace previously frozen ids')
    ids_path.write_text(json.dumps(frozen, indent=2) + '\n')
    rows = []
    for key in common:
        if key[0] not in splits:
            continue
        for task_index, task in enumerate(TASKS):
            rows.append({'id': '__'.join((*key, task)), 'group': key[0], 'generator': key[1],
                         'difficulty': key[2], 'task': task, 'split': splits[key[0]],
                         'label': int(maps[0][key][task_index * 2 + 1] == 1.0),
                         'programmatic_score': maps[0][key][task_index * 2 + 1],
                         'answers': [int(values[key][task_index * 2] == 1.0) for values in maps],
                         'raw_judge_scores': [values[key][task_index * 2] for values in maps]})
    (derived / 'paired-rows.json').write_text(json.dumps({'judges': [name for name, _ in JUDGES], 'rows': rows}, separators=(',', ':')) + '\n')
    report = {'source_revision': '13ac79a58bb39ded101e1222f1bdb80dcfbe27f6',
              'parquet_revision': REVISION, 'columns': COLUMNS, 'availability': availability,
              'eligible_base_ids': len(groups), 'frozen_base_ids': len(selected), 'paired_items': len(rows),
              'split_base_ids': {'train': 600, 'development': 200, 'test': 200},
              'source_body_bytes': sum(r['body_bytes_read'] for r in ledger),
              'frozen_ids_sha256': sha(ids_path), 'paired_rows_sha256': sha(derived / 'paired-rows.json'),
              'outcome_scoring_performed': False}
    (derived / 'acquisition-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ['eligible_base_ids', 'frozen_base_ids', 'paired_items', 'source_body_bytes', 'outcome_scoring_performed']}, indent=2), flush=True)


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    with (ROOT / 'sources/acquisition.lock').open('w') as process_lock:
        fcntl.flock(process_lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
