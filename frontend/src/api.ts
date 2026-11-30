export const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, options)
  if (!response.ok) { const detail = await response.json().catch(() => ({ detail: response.statusText })); throw new Error(detail.detail || 'Request failed') }
  return response.json()
}
export type Dataset = { id:number; name:string; source:string; complaint_count:number; created_at?:string }
export type Complaint = { id:number; complaint_id:string; complaint_text:string; date:string|null; location:string|null; department:string|null; category:string|null; status:string|null; priority:string|null; confidence:number|null; synthetic:boolean; resolution_text:string|null }
export type Summary = { total:number; resolved:number; open:number; recurring:number; recurrence_rate:number; avg_resolution_days:number|null; high_risk:number; trend:{month:string;count:number}[]; categories:{name:string;value:number}[]; departments:{name:string;value:number}[]; hotspots:{name:string;value:number}[]; top_issues:{id:string;title:string;category:string;count:number;locations:string[];first_reported:string|null;last_reported:string|null}[] }
export type Group = { id:string; title:string; category:string; count:number; first_reported:string|null; last_reported:string|null; locations:string[]; departments:string[]; trend:{month:string;count:number}[]; examples:Complaint[]; hypotheses:{title:string;explanation:string;confidence:number;confidence_note:string;evidence:string[];alternatives:string[];missing_data:string[];investigation:string;label:string}[]; actions:Action[] }
export type Action = {title:string;kind:string;department:string;priority:string;expected_impact:string;deadline:string;verification:string;reason:string;issue_id:string;status:string}
export const api = {
 datasets:()=>request<Dataset[]>('/datasets'),
 summary:(id:number)=>request<Summary>(`/datasets/${id}/summary`),
 complaints:(id:number,q='',category='',status='')=>request<{items:Complaint[];total:number}>(`/datasets/${id}/complaints?q=${encodeURIComponent(q)}&category=${encodeURIComponent(category)}&status=${encodeURIComponent(status)}`),
 recurring:(id:number)=>request<Group[]>(`/datasets/${id}/recurring`),
 actions:(id:number)=>request<Action[]>(`/datasets/${id}/actions`),
 preview:(file:File)=>{const form=new FormData();form.append('file',file);return request<{filename:string;validation:{input_rows:number;valid_rows:number;rejected_rows:{row:number;reason:string}[];missing_fields:string[];columns:Record<string,boolean>};preview:Record<string,unknown>[]}>(`/uploads/preview`,{method:'POST',body:form})},
 upload:(file:File)=>{const form=new FormData();form.append('file',file);return request<{dataset:Dataset;validation:unknown}>(`/datasets/upload`,{method:'POST',body:form})},
 ask:(id:number,question:string)=>request<{answer:string;basis:{complaints_count:number;groups_count:number};disclaimer:string}>(`/datasets/${id}/assistant`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})}),
 deleteDataset:(id:number)=>request<{deleted:number}>(`/datasets/${id}`,{method:'DELETE'}),
}
