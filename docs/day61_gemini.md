# Public Gemini and administrator controls

The public demo sends only a predefined fictional pattern and a bounded
sentence count to Gemini after consent. Images, arbitrary edits, research
assets and user medical data stay outside the provider request. The server
applies the structured fictional report schema and mandatory disclaimer.
It fits or shortens the draft locally using the existing PNG embedding
engine. Edits require fresh review before embedding.

```mermaid
flowchart LR
    Visitor --> Consent[Choose fictional scenario and consent]
    Consent --> Limits[Server request and quota gates]
    Limits -->|Available| Gemini[Gemini text generation]
    Limits -->|Unavailable| Offline[Offline fictional template]
    Gemini --> Fit[Validate schema and fit UTF-8 payload]
    Offline --> Fit
    Fit --> Review[Explicit review and approval]
    Review --> RDH[Existing reversible PNG engine]
```

## Set up the existing Render Free service

1. Use a Google Gemini project with access to `gemini-3.5-flash-lite` and
   billing disabled before enabling public traffic. Google's standard pricing
   lists free-tier input and output for eligible projects and paid prices of
   USD 0.30 input and USD 2.50 output per million tokens as of 10 December
   2026. Current quota depends on the project and tier.
2. Choose a strong unique admin password and run
   `./.venv/Scripts/python.exe -m scripts.admin_password_hash` in a private
   terminal. Save the verifier directly in Render as
   `GRIDEH_ADMIN_PASSWORD_HASH`. Keep the password and verifier private.
3. In the existing Render Free service's **Environment** page, enter
   `GEMINI_API_KEY` directly, set `GRIDEH_GEMINI_MODEL=gemini-3.5-flash-lite`,
   and set `GRIDEH_PUBLIC_GEMINI=1` when authorized. Optionally set
   `GRIDEH_GEMINI_DAILY_BUDGET` from 1 to 100. The default is 15 attempts.
   The service supports Google's current authorization-key format.
4. Redeploy the reviewed commit to the existing Free service. The UI
   reports authorization and runtime availability in Settings. Sign in
   through **Gemini administration**. Use only fictional inputs.

[Google model catalog](https://ai.google.dev/gemini-api/docs/models) ·
[pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) ·
[rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) ·
[Render Free limitations](https://render.com/docs/free)

## Replace a credential

```mermaid
flowchart LR
    Login[Admin login] --> Test[Google model metadata GET]
    Test -->|Rejected| Keep[Keep active credential]
    Test -->|Validated and activation requested| Swap[Swap in memory]
    Swap --> Runtime[Opaque identifier and audit event]
    Runtime --> Render[Persist manually in Render Environment]
```

The masked identifier contains random characters, independent of the key.
The key is sent in a TLS request body from the administrator's form and is
never returned. The form clears on submission. Admin authentication uses
PBKDF2-SHA256, Secure HttpOnly SameSite-Strict sessions, an exact HTTPS
Origin check, and an application login budget. Status and changes require
authentication. Metadata validation confirms model access and supported
operations. It cannot prove that Google will accept a generation request.

Runtime replacement and toggles live only in the current server process.
They survive refresh or admin sign-out and are lost on restart, idle
spin-down, or deploy. For durable changes update Render-managed
environment settings and redeploy. Render management credentials are not
required by the application.

## Application budget and fallback

```mermaid
flowchart LR
    Request --> Budget[One provider slot and bounded application attempts]
    Budget -->|Allowed| Provider
    Budget -->|Exhausted| Fallback[Offline template]
    Provider -->|429| Cooldown[Cooldown and no automatic retry]
    Provider -->|Short transient failure| Retry[At most one bounded retry]
    Provider -->|Other failure| Fallback
    Cooldown --> Fallback
    Retry -->|Fails| Fallback
```

The provider allows three attempts per browser session per UTC day, one
concurrent provider operation, and the configured daily application budget.
These process-local counters reset on restart. They are application
statistics. Provider limits apply at the Google project level and may
still be exhausted after replacement within the same project. The
application never automatically rotates keys. Gemini generates a payload;
the existing reversible data hiding algorithm performs embedding and recovery.
