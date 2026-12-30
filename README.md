# tsqr-bishop

This repository holds the configuration of [bishop](https://github.com/lstbob/bishop) for TownSquare (TSQR). bishop is the tool that takes a labeled GitHub issue to a pull request. The code of the tool is only in the bishop repository.

| Path | Content |
|---|---|
| `cloud/config.toml` | The settings of the cloud watcher |
| `projects/tsqr.toml` | The repositories, checks and rules of TSQR |
| `projects/README.md` | Notes about the TSQR project file |
| `.github/workflows/bishop-cloud.yml` | Starts the watcher from a fixed release of bishop. The watcher also starts every hour as a backup |
| `.github/workflows/import-state.yml` | Imports the saved work folder of an old watcher. Use it one time when the watcher moves |
| `.github/workflows/notify.yml` | Opens an alert issue in this repository |
| `.github/workflows/check-secrets.yml` | Tests the three secrets. Start it by hand after you change one |
| `tests/` | Checks of the configuration |

This repository is not in the `repos` list of the project. bishop must not change its own rules.

## Secrets

Add these secrets in Settings, Secrets and variables, Actions:

1. `BISHOP_GH_TOKEN`: a token with the scopes `repo` and `workflow`.
2. `BISHOP_PACKAGES_TOKEN`: a personal access token (classic) with only the scope `read:packages`.
3. `CLAUDE_CODE_OAUTH_TOKEN`: the token from `claude setup-token`.

## Use a new release of bishop

1. In `bishop-cloud.yml`, set the new version tag in `uses` and in `bishop-ref`. The two values must be the same.
2. Run the tests.

## Run the tests

```sh
git clone https://github.com/lstbob/bishop ../bishop
PYTHONPATH=../bishop python3 -m unittest discover -s tests
```

Only one cloud watcher may run for these repositories.
