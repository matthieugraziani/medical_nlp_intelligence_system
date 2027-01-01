# Security posture and temporary exceptions

## Automated controls

The repository runs:
- pip-audit against runtime and optional dependency requirement files;
- Bandit static analysis on application and CLI code;
- Gitleaks secret scanning with full Git history;
- CodeQL Python analysis;
- Dependabot updates for Python dependencies and GitHub Actions.

## Temporary dependency exception

| Advisory | Package | Status | Rationale and action |
|---|---|---|---|
| [GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) | Pillow (transitive dashboard dependency) | Temporarily ignored by pip-audit | The advisory lists 13.1.0 as patched, but the CI package index currently exposes only up to 13.0.0. Requiring 13.1.0 makes clean installs fail. The dashboard does not call Pillow ImageMath or accept image uploads. The workflow suppresses only this advisory; remove the exception as soon as the patched distribution is available and verify the resolved version. |

This exception is not a claim that the dependency is vulnerability-free. Recheck
the advisory and package index before each release. Do not add code that uses
ImageMath on untrusted images while this exception remains active.


## Notification secrets

Les webhooks Slack et les identifiants SMTP doivent être stockés uniquement dans
GitHub Actions Secrets ou dans un fichier `.env` local ignoré par Git. Le
connecteur Slack n'accepte que le domaine officiel `hooks.slack.com` en HTTPS.
Les notifications transmettent uniquement des titres, sources et URL publiques ;
elles n'envoient pas de texte clinique ni de résumés complets.
