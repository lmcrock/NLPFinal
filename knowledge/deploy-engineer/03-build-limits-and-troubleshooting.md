# 03 — Build limits and troubleshooting

Sources:
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md
- https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview.md
- https://docs.netlify.com/build/configure-builds/manage-dependencies.md (Dependency cache)
- https://answers.netlify.com/t/build-timeout-and-node-settings/52546 (community forum, search excerpt)
- https://answers.netlify.com/t/extending-build-time/116675 (community forum, search excerpt)
- https://answers.netlify.com/t/increase-build-timeout/113634 (community forum, search excerpt)

Retrieved: 2026-12-01

## Build time limit
- No current docs.netlify.com page read for this note states a build time limit (overview, troubleshooting, manage-deploys, env-vars pages checked).
- (community forum) Netlify staff: "The default build time for sites is always 15 minutes". Support has raised individual sites to 30 minutes; a thread says "increase the build limit to a maximum of 30 minutes". Treat 15 min as the working budget.
- Build minutes / credits: deleted deploys still count in "aggregated build minute counts"; deleting deploys "does not reduce costs ... or help you preserve build minutes". Plan quotas were not verified here (pricing is credit-based; see Netlify billing FAQ).

## Best-practice order (troubleshooting page)
1. "first make sure it builds locally in your own development environment."
2. "ensure the package versions we use to build match yours" ("That's the leading cause of build failure.")
3. Check available software at build time.

## Common failures (docs)
- `command not found`: the tool was not installed; add the right dependency file (`requirements.txt` for pip) in the base directory.
- Build command named `build`: fails with "a strange build log".
- `exit status 128`: Netlify lacks permission to clone the repo; relink the repository.
- Fails on warning: `CI=true` makes some tools strict; prefix `CI=''`.
- Case sensitivity: Linux FS is case sensitive.
- Large files: "Files over 10 MB in size are not well-supported by our CDN and may fail to upload to our system, causing your entire deploy to fail."
- Tens of thousands of HTML files cause long processing (not failure).
- Post processing retries 4 times then fails the deploy. Unprocessable redirect/header rules are reported "near the end of the build log and in the Deploy Summary" but do "not cause the build or deploy to fail".
- `Page not found` after deploy: check the publish directory setting.
- Core Starter plan + organization-owned private GitHub repo: builds fail.

## Cache, retry, cancel, rollback
- Retry: "you can retry your deploy with the latest branch commit. You can also retry your deploy with a cleared cache." Retry builds from the branch HEAD, not the original SHA.
- Troubleshooting page names the option "Retry without cache".
- Cancel: deploy detail page > **Cancel deploy** > **Yes, cancel deploy**.
- Rollback: **Publish Deploy** on any earlier successful deploy; "Rollbacks are instantaneous." A later auto-published production deploy overwrites it.
- Lock: **Lock to stop auto publishing** keeps the current deploy live while new ones still build.
- Skip a deploy: put `[skip ci]` or `[skip netlify]` in the commit message (or PR title for Deploy Previews).
- Retention: deploys auto-deleted after 30 days (90 on paid), except the published deploy and latest successful production/branch deploys.
- "Why did it fail?" AI diagnosis does not consume credits; "Fix with agent" does.

## Build queueing
- System queue, team queue (concurrent builds exceed team capacity; label "Enqueued: Awaiting Capacity"), context queue (same context builds run sequentially; newest wins).

## Build logs
- Each deploy has a deploy log in the Deploys tab; it lists software versions used. Locally, `netlify build` reproduces the build (see 05).

## Gotchas
- A failing step inside a multi-line command only fails the build if steps are chained with `&&` (or `set -e`).
- Network fetches during build (spaCy model from GitHub, NLTK data) are the most likely flaky points; retry once, then pin URLs.
- Cleared cache means the next build is slower (full pip install of spaCy and its deps).

## Applying this in OR Insight
- Budget: pipeline should finish well under 15 min (community-sourced limit); log timing per stage (`time python ...`).
- Keep any generated asset under 10 MB (split `comments.json` if it grows; check `nltk_data.zip` size).
- First response to an odd failure: "Retry without cache"; second: reproduce with `netlify build` locally using Python 3.12.
- Use `[skip netlify]` on docs-only commits to save build minutes.
- If a bad deploy goes live before a demo, use **Publish Deploy** on the last good one.
