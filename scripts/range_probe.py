"""Inspect a public parquet footer with explicit range and byte limits."""
import io
import json
import urllib.request
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


class BoundedRangeFile(io.RawIOBase):
    def __init__(self, url, size, byte_limit=4 * 1024 * 1024):
        self.url, self.size, self.byte_limit = url, size, byte_limit
        self.position = self.transferred = self.requests = 0
        self.cache = {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        target = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        if not 0 <= target <= self.size:
            raise ValueError('Seek outside source file')
        self.position = target
        return target

    def read(self, count=-1):
        if count < 0 or count > 512 * 1024:
            raise ValueError('Unbounded or large source read refused')
        count = min(count, self.size - self.position)
        if count == 0:
            return b''
        key = self.position, count
        if key not in self.cache:
            if self.transferred + count > self.byte_limit:
                raise ValueError('Source transfer byte limit exceeded')
            request = urllib.request.Request(self.url, headers={'Range': f'bytes={self.position}-{self.position+count-1}'})
            with urllib.request.urlopen(request, timeout=20) as response:
                if response.status != 206:
                    raise ValueError(f'Server does not honor byte ranges: HTTP {response.status}')
                content = response.read(count + 1)
                if len(content) != count:
                    raise ValueError('Unexpected range response length')
            self.cache[key] = content
            self.transferred += count
            self.requests += 1
        self.position += count
        return self.cache[key]


if __name__ == '__main__':
    info = json.loads((ROOT / 'sources/viewer-feasibility/parquet.json').read_text())['parquet_files'][0]
    source = BoundedRangeFile(info['url'], info['size'])
    parquet = pq.ParquetFile(source)
    metadata = parquet.metadata
    columns = []
    for index in range(metadata.row_group(0).num_columns):
        col = metadata.row_group(0).column(index)
        total = sum(metadata.row_group(group).column(index).total_compressed_size for group in range(metadata.num_row_groups))
        columns.append({'column': col.path_in_schema, 'compressed_bytes_all_rows': total})
    report = {'rows': metadata.num_rows, 'row_groups': metadata.num_row_groups,
              'source_bytes': info['size'], 'footer_bytes_read': source.transferred,
              'requests': source.requests, 'columns': columns}
    (ROOT / 'sources/viewer-feasibility/footer.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
