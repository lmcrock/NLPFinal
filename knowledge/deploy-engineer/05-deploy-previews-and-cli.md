# 05 — Deploy Previews, branch deploys, Netlify CLI

Sources:
- https://docs.netlify.com/deploy/deploy-types/deploy-previews.md
- https://docs.netlify.com/deploy/deploy-types/branch-deploys.md
- https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli.md
- https://docs.netlify.com/api-and-cli-guides/cli-guides/local-development.md
- https://cli.netlify.com/commands/deploy/
- https://cli.netlify.com/commands/build/
- https://cli.netlify.com/commands/link/
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md (cache keys)

Retrieved: 2026-12-01

## Deploy Previews
- "Deploy Previews allow you and your team to preview, review, and experience changes to any part of your site without having to publish them to production."
- Triggered by opening pull/merge requests in a connected repo (GitHub, GitLab, Bitbucket, Azure DevOps, Cursor Origin) or by an agent run that changes files.
- URL: `deploy-preview-42--mysitename.netlify.app`.
- Enable/disable: Project configuration > Developer settings > Continuous deployment > Branches and deploy contexts > **Configure**.
- Context: `deploy-preview` (`CONTEXT=deploy-preview`; `[context.deploy-preview]` in netlify.toml).
- Netlify Drawer: comments, screenshots, video on previews; shortcut `⌘\` (Mac) / `^\` (Win/Linux).
- Skip a preview: `[skip ci]` or `[skip netlify]` in the PR title.
- Cache: preview gets its own build cache, falling back to production cache first time.

## Branch deploys
- "A branch deploy is a deploy generated from a specific branch ... Each branch gets its own live URL that updates automatically when you push changes".
- Enable: same settings page; **All** (excludes production branch) or **Let me add individual branches** (supports prefix `features/*`).
- URL: `staging--mysitename.netlify.app`.
- Context `branch-deploy`, or `[context.<branch>]` for one branch.

## Netlify CLI
Install: `npm install -g netlify-cli` (needs Node.js 18.14.0 or later). Then `netlify login`.

### Linking
- `netlify init`: create/connect a site with continuous deployment (`--manual` for non-GitHub hosts).
- `netlify link`: "Link a local repo or project folder to an existing project on Netlify". Flags: `--id`, `--name`, `--git-remote-url`, `--git-remote-name`, `--auth`, `--filter`, `--debug`.
  `netlify link --name my-project-name`
- Local link state location is not documented on the pages read (commonly `.netlify/`; add it to `.gitignore`, unverified).

### netlify build
- "Build on your local machine"; mimics Netlify build incl. Build Plugins. Run from root of linked repo.
- Flags: `--context` (default "value of CONTEXT or production"), `--dry` ("show instructions without running them"), `--offline`, `--filter`, `--debug`, `--auth`.
  `netlify build --context deploy-preview`
- Netlify's automatic `pip install -r requirements.txt` dependency step is part of the Netlify build image; whether the CLI replicates it locally is not documented. Install requirements into a local venv yourself before `netlify build` (unverified assumption: safest).

### netlify dev
- Local proxy server "that includes edge logic for custom headers and redirects, environment variables, and Netlify Functions". Default port 8888.
- `[dev] framework = "#static"` forces a static file server; `publish` sets the folder.
- Uses env vars for `dev`/`all` contexts; `--context` to change.

### netlify deploy
- "Builds your project locally, or on Netlify with --remote, and deploys it to Netlify. Creates a draft deploy by default."
- Flags: `--dir` ("Specify a folder to deploy"), `--prod` ("Deploy to production"), `--no-build` ("Do not run build command before deploying. Only use this if ... your project has already been built."), `--alias` (draft subdomain prefix, max 37 chars), `--message`, `--site`, `--auth`, `--json`, `--functions`, `--context`, `--prod-if-unlocked`, `--remote`, `--open`.
- Folder resolution order: command flags > `netlify.toml` at project root > UI settings.
```bash
netlify deploy --dir=site --no-build             # draft URL
netlify deploy --dir=site --no-build --prod      # production
netlify deploy --dir=site --alias=demo --no-build
```

## Gotchas
- `netlify deploy` now runs the build by default; use `--no-build` when `site/` is already generated, or the full NLP pipeline reruns.
- Draft deploys are not Deploy Previews: they have no PR and use the `--alias`/hash URL.
- Match local Node (>= 18.14) for the CLI and local Python 3.12 for the pipeline.
- `CONTEXT` default differs: `netlify build` defaults to production; `netlify deploy --context` defaults to dev.

## Applying this in OR Insight
- Local loop: `python -m venv .venv && pip install -r requirements.txt`, then `netlify build` (or run the pipeline directly), then `netlify dev` to serve `site/` with headers applied.
- Demo checks: `netlify deploy --dir=site --no-build` gives a draft URL to test Pyodide/worker loading before `--prod`.
- Use Deploy Previews on PRs so graders/teammates can review dashboard changes; check the preview's deploy log for pipeline timings.
- Add `.netlify/` to `.gitignore` after `netlify link`.
