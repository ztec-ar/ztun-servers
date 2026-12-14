# ztun-servers

The server list for the ZTUN Android VPN client, and the tooling that builds and signs it.

The app fetches `servers.json` from this repository, verifies an Ed25519 signature against a public key pinned in the APK, and refuses anything unsigned, tampered with, expired, or older than the list it already has.

## Status

`servers.json` is not committed yet on purpose. The list has to be signed with the private key that matches the app's pinned public key (`OvZbQC4HVFcbLF4ZcBE3J+vyZpp7OH9iK2TJYHhIfnQ=`), and a list signed with any other key would be rejected by the app - a rejected list in the live path is worse than no list.

Until a correctly signed `servers.json` is committed, these URLs return 404 and the app falls back to its baked-in asset list.

## Files

    servers.json    the signed manifest the app fetches (schema 1)
    refresh.sh      one command: links -> profiles.json -> servers.json
    ParseAll.kt     source of the parser entry point, so nobody has to trust a jar
    ztun-parse.jar  the compiled parser (ShareLinkParser + Profile), 142 KB
    sign_servers.py the signer
    worker.js       the Cloudflare Worker that mirrors servers.json

`lib/` is created on first run and holds the three Maven jars the parser needs.

## Publishing a list

    ZTUN_KEY=/path/to/private.key ./refresh.sh links/verified-links.txt

The script parses every link with the app's own `ShareLinkParser`, writes `build/profiles.json`, signs it, and writes `servers.json` at the repo root. Commit that file. `list_version` defaults to date+hour, so it always increases; the app rejects a lower version, so never hand-edit it downward.

Layout the script expects:

    links/verified-links.txt    one share link per line
    keys/private.key            the Ed25519 private key (never commit this)
    build/profiles.json         generated
    servers.json                generated, commit this one

## URLs

    raw       https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json
    jsDelivr  https://cdn.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json
    purge     https://purge.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json

The app tries mirrors in order and keeps a last-known-good copy plus the baked-in asset list, so a blocked mirror degrades instead of bricking.

## Cloudflare Worker mirror

`worker.js` serves `servers.json` from this repo at `servers.<your-domain>` with `cache-control: max-age=300` and passes the ETag through. Deploy with `wrangler deploy` after setting the route and the upstream URL (it already points at `ztec-ar/ztun-servers`).

Checks after publishing:

    curl -sI https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json | grep -i etag
    curl -s  https://cdn.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json | head -c 200
    curl -sI https://servers.<your-domain>/servers.json | grep -iE 'cache-control|etag'

## About the servers in the list

They are public, free, and other people's machines. They die within days, their owners can see the traffic that passes through them, and nothing here says who runs them. Do not put banking, work, or anything private through them.
