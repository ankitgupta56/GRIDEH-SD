# Gemini setup and consent

The offline fictional report provider works without credentials. To enable
Gemini for local use, create the Git-ignored file `D:\GRIDEH-SD\.env`
and add these two assignments, using an API key you control and a model
that it can access:

```dotenv
GEMINI_API_KEY=your_key_here
GRIDEH_GEMINI_MODEL=gemini-model-enabled-for-your-key
```

The Windows local launcher reads these two unquoted values. Inherited process
environment variables take precedence. Restart the local application after
configuration. Keep credentials out of chat, source control, and the tracked
`.env.example` template.

In **Synthetic reports**, select a fictional scenario and Gemini, then
explicitly consent to the external request. Review the generated content and
approve it before checking capacity and embedding. Gemini receives a fictional
pattern and bounded length. The demo profile disables Gemini.

Controlled mocks verify consent rejection, absent configuration, invalid key,
unsupported model, throttling, timeout, network failure and invalid response.
The initial authorized request returned HTTP 502 with `REPORT_PROVIDER`.
One separately authorized request using `gemini-3.5-flash-lite` succeeded.
After explicit user approval, report and cover recovery matched exactly.
Future live requests require separate authorization.
