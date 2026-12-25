export type Capabilities = { mode: 'local' | 'demo'; uploads: boolean; gemini: boolean; gemini_state?: string; admin_configured?: boolean; max_side: number; expires_seconds: number }
export function geminiStatus(capabilities?: Capabilities) {
  if (capabilities?.gemini) return 'Gemini available with explicit consent'
  if (capabilities?.gemini_state === 'quota_exhausted') return 'Gemini quota or rate limit reached. Offline mode active.'
  if (capabilities?.gemini_state === 'temporarily_unavailable') return 'Gemini temporarily unavailable. Offline mode active.'
  if (capabilities?.gemini_state === 'disabled') return 'Gemini disabled by administrator. Offline mode active.'
  return 'Offline mode active'
}
export type Model = { id: string; name: string; status: string; available: boolean; role: string; device: string }
export type Sample = { id: string; title: string; image: string }
export type Options = { predictor: string; policy: string; label: string; threshold: number; compress: boolean; allow_hia: boolean }
export type Chart = { id: string; title: string; source: string; scope: string; rows: Record<string, string | number | boolean | null>[]; series: string[]; chart: string; unit: string }
export type Research = { charts: Chart[]; counts?: Record<string, number>; message?: string }
export type Result = {
  success: boolean; error_code?: string; exact?: boolean; stego_id?: string;
  artifacts?: Record<string,string>; text?: string; report?: Record<string,string>;
  required_bytes?: number; available_pixel_bytes?: number; kind?: string;
  checksum_consistent?: boolean; independent_cover_match?: boolean | null;
  independent_payload_match?: boolean | null;
  histogram?: { original: number[]; stego: number[] }; prediction_error?: number[];
  preview?: { stride: number; original: number[][]; stego: number[][] };
  regions?: {region:string; pixels:number; candidates:number; safe_bits:number; mae:number|null; protected:boolean}[];
  blocks?: {rows:number; cols:number; features:number[][]}; side?: number; shape?: number[];
  [key:string]: unknown;
}
export const defaults: Options = {predictor:'median', policy:'uniform', label:'unknown', threshold:1, compress:true, allow_hia:false}
export const defaultCoverSample = 'brain-mri'
export async function api<T>(path:string, init?:RequestInit): Promise<T> {
  const response = await fetch('/api/v1'+path, {credentials:'same-origin',signal:AbortSignal.timeout(40000),...init})
  const data = await response.json().catch(()=>null)
  if (!response.ok) throw new Error([data?.error?.message ?? 'Request failed.',data?.error?.resolution].filter(Boolean).join(' '))
  return data as T
}
export function post<T>(path:string, values:Record<string, File|string|undefined>) {
  const form = new FormData()
  Object.entries(values).forEach(([key,value])=>{ if(value!==undefined) form.append(key,value) })
  return api<T>(path,{method:'POST',body:form})
}
export function json<T>(path:string, value:unknown) {
  return api<T>(path,{method:'POST',headers:{'Content-Type':'application/json'}, body:JSON.stringify(value)})
}
export function n(value:unknown, digits=4) {
  return typeof value==='number' ? value.toLocaleString(undefined,{maximumFractionDigits:digits}) : value==null?'—':String(value)
}
export function download(name:string, data:string, type='application/json') {
  const url=URL.createObjectURL(new Blob([data],{type}))
  const link=document.createElement('a')
  link.href=url; link.download=name; link.click()
  window.setTimeout(()=>URL.revokeObjectURL(url),1000)
}
export function utf8Size(value:string) { return new TextEncoder().encode(value).length }
export function safeCsv(rows:Chart['rows'], keys:string[]) {
  const cell=(value:unknown)=> {
    let text=String(value??'')
    if(typeof value==='string' && /^[=+@\-\t\r]/.test(text))text="'"+text
    return '"'+text.replaceAll('"','""')+'"'
  }
  return [keys.map(cell).join(','), ...rows.map(row=>keys.map(key=>cell(row[key])).join(','))].join('\n')
}
