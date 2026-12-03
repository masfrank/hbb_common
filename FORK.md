# RustDesk fork of hbb_common

This fork exists only to carry the `masfrank/rustdesk` build-time customizations of
[hbb_common](https://github.com/rustdesk/hbb_common). Everything else is upstream, unmodified.

## What is customized

1. `src/config.rs`
   - `RENDEZVOUS_SERVERS` and `RS_PUB_KEY` are read from the build-time environment
     (`CUSTOM_RENDEZVOUS_SERVER`, `CUSTOM_RS_PUB_KEY`) instead of the public RustDesk servers.
   - The service ports move off the public `21114-21119` range to `31264-31269`.
2. Test-only port literals in `src/lib.rs`, `src/websocket.rs` and `tests/*.rs` follow the same shift.

The `env!` calls are deliberate: a build without those variables must fail instead of silently
falling back to the public server.

## Rebasing onto a new upstream commit

RustDesk pins this crate through the `libs/hbb_common` submodule. When rustdesk upstream bumps that
pointer, rebase the customization onto the new commit instead of merging:

```sh
# in a clone of this fork: origin = masfrank/hbb_common, upstream = rustdesk/hbb_common
git fetch upstream
NEW=<the commit rustdesk's new tag pins>
git checkout -b custom-<rustdesk-version> "$NEW"
python3 tools/apply-custom.py        # rewrites the files above, safe to re-run
git commit -am "custom: env-based servers and 312xx ports for rustdesk <version>"
git push origin custom-<rustdesk-version>
```

Then point the `libs/hbb_common` submodule in `masfrank/rustdesk` at the new commit:

```sh
git -C libs/hbb_common fetch origin
git -C libs/hbb_common checkout <new-commit>
git add libs/hbb_common
```
