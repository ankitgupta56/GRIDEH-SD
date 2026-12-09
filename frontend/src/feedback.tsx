export function Failure({error}:{error:unknown}) { return error ? <p className="notice error" role="alert">{error instanceof Error?error.message:String(error)}</p>:null }
