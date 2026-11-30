export const dispositions=['inspect second opinion','request independent review','defer'];
export function category(item){
 const a=item.outputs['nominal@2'].prediction,b=item.outputs['conservative@2'].prediction;
 return a===b?'unchanged':b===item.row.label?'fix':'regression';
}
export function queue(data,filter,task){
 if(!['all','changes','fix','regression','unchanged'].includes(filter)||!['all','tool_selection','query_coverage'].includes(task))throw Error('Choose a saved queue and criterion.');
 return data.cases.filter(item=>(task==='all'||item.row.task===task)&&(filter==='all'||filter==='changes'&&category(item)!=='unchanged'||category(item)===filter));
}
export function packet(data,id,disposition,notes=''){
 const item=data.cases.find(item=>item.row.id===id);
 if(!item||!dispositions.includes(disposition))throw Error('Choose a saved case and review disposition.');
 return {schema:'paired-judge-review-v2',scope:'Saved primary paths against a programmatic reference; no new judge call or human correctness guarantee',case_id:id,criterion:item.row.task,generator:item.row.generator,difficulty:item.row.difficulty,programmatic_reference:item.row.label,comparison:category(item),policies:['nominal','fixed_order','conservative'].map(method=>{
  const o=item.outputs[method+'@2'];return {method,prediction:o.prediction,verdict_units:o.cost,nominal_label1_posterior:o.posterior,observed_path:o.path.map(judge=>({judge_index:judge,judge_name:data.summary.judges[judge],saved_verdict:item.row.answers[judge]}))};
 }),reviewer_disposition:disposition,notes};
}
