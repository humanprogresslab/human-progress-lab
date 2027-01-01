# Social sign-in

Google and X are optional. If a provider's client id or secret is unset, that
button is hidden and the rest of sign-in still works.

## Environment

| Variable | Purpose |
|---|---|
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google OIDC web client |
| `X_CLIENT_ID` / `X_CLIENT_SECRET` | X OAuth 2.0 app |
| `HPL_TERMS_LIVE` | Set to `1` only after Terms are approved. Default off. |
| `HPL_OAUTH_MOCK` | Local visual QA only. Ignored in production. |

Production callback URLs:

- `https://human-progress-lab.com/auth/google/callback`
- `https://human-progress-lab.com/auth/x/callback`

Google scopes: `openid email profile`. X scopes: `users.read tweet.read users.email`.
X accounts with no email still get an account keyed by the X user id.

## Terms gate

`/terms` is a placeholder. In production it returns 404 until `HPL_TERMS_LIVE`
is on. The consent line always mentions Terms; the word is a link only when
the page is live (or when not in production).

## Roles

Picker values: `researcher`, `builder`, `funder`, `practitioner`, `just_following`.
Startup migration maps existing `curious` and `journalist` rows to
`just_following` and logs the count and handles.
