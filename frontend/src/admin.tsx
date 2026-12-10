import { useEffect, useState, type FormEvent } from 'react'
import { api, json } from './api'

type Status = {
  state:string; enabled:boolean; model:string|null; key_identifier:string|null
  last_success:string|null; last_error:string|null
  successful_requests:number; failed_requests:number; attempts_today:number
  daily_application_budget:number; offline_fallback:boolean
}

export default function Admin() {
  const [status,setStatus]=useState<Status>()
  const [busy,setBusy]=useState(false)
  const [notice,setNotice]=useState('')
  const [error,setError]=useState('')

  useEffect(()=>{
    let mounted=true
    void api<Status>('/admin/status').then(value=>{if(mounted)setStatus(value)}).catch(()=>{})
    return ()=>{mounted=false}
  },[])

  async function run(action:()=>Promise<void>) {
    setBusy(true);setNotice('');setError('')
    try {await action()} catch(failure) {
      setError(failure instanceof Error?failure.message:'Could not complete the action.')
      if (status) {
        try {setStatus(await api<Status>('/admin/status'))} catch {setStatus(undefined)}
      }
    } finally {setBusy(false)}
  }

  function login(event:FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form=event.currentTarget
    const password=String(new FormData(form).get('password')??'')
    form.reset()
    void run(async()=>{
      await json('/admin/login',{password})
      setStatus(await api<Status>('/admin/status'))
    })
  }

  function replace(event:FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form=event.currentTarget
    const key=String(new FormData(form).get('key')??'')
    const activate=(event.nativeEvent as SubmitEvent).submitter?.getAttribute('value')==='activate'
    form.reset()
    void run(async()=>{
      await json('/admin/key',{key,activate})
      setStatus(await api<Status>('/admin/status'))
      setNotice(activate?'Validated and activated until service restart.':'Validated for model metadata access. The active credential is unchanged.')
    })
  }

  return <><header className="page-title"><h1>Gemini administration</h1></header>
    {error&&<p role="alert" className="notice error">{error}</p>}
    {notice&&<p role="status" className="notice">{notice}</p>}
    {!status?<form className="card stack" onSubmit={login} autoComplete="off">
      <label>Administrator password<input name="password" type="password" required maxLength={256} autoComplete="off"/></label>
      <button disabled={busy}>Sign in</button>
    </form>:<>
    <section className="card stack">
      <h2>Provider status</h2>
      <dl>
        <dt>Availability</dt><dd>{status.state.replaceAll('_',' ')}</dd>
        <dt>Model</dt><dd>{status.model??'Unconfigured'}</dd>
        <dt>Credential identifier</dt><dd>{status.key_identifier??'Unconfigured'}</dd>
        <dt>Last successful request</dt><dd>{status.last_success??'None observed'}</dd>
        <dt>Last error category</dt><dd>{status.last_error??'None observed'}</dd>
        <dt>Requests observed by this instance</dt><dd>{status.successful_requests} successful, {status.failed_requests} failed</dd>
        <dt>Application attempts today</dt><dd>{status.attempts_today} of {status.daily_application_budget}. Google project quota is managed separately.</dd>
        <dt>Offline fallback</dt><dd>{status.offline_fallback?'Available':'Unavailable'}</dd>
      </dl>
      <button disabled={busy} onClick={()=>void run(async()=>{
        setStatus(await json<Status>('/admin/provider',{enabled:!status.enabled}))
      })}>{status.enabled?'Disable Gemini':'Enable Gemini'}</button>
      <button disabled={busy} onClick={()=>void run(async()=>{
        await json('/admin/logout',{})
        setStatus(undefined)
      })}>Sign out</button>
    </section>
    <form className="card stack" onSubmit={replace} autoComplete="off">
      <h2>Replace runtime credential</h2>
      <p>Runtime changes clear on restart. Use Render environment settings for a durable change.</p>
      <label>Replacement API key<input name="key" type="password" required minLength={20} maxLength={128} autoComplete="off"/></label>
      <button type="submit" value="test" disabled={busy}>Test only</button>
      <button type="submit" value="activate" disabled={busy}>Validate and replace</button>
    </form></>}
  </>
}
