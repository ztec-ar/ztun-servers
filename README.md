# ZTUN server list - build, sign, host

Everything here is produced from links that passed a real handshake, not a port check.

## What is in this folder

    links/verified-links.txt   38 links as received (16 VLESS, 14 Shadowsocks, 8 Trojan, 38 distinct hosts)
    build/profiles.json        the same 38, parsed by the app's own ShareLinkParser into the Profile model
    public/servers.json        the signed manifest (schema 1) that the app fetches
    keys/demo-public.b64       the demo key's public half - NOT the app's pinned key
    keys/demo-private.key      the demo key's private half, throwaway, delete it once the real key signs
    tools/ztun-parse.jar       the parser, built from the project's ShareLinkParser + Profile, runnable anywhere with java
    tools/lib/                 kotlin-stdlib + kotlinx-serialization jars the parser needs
    tools/sign_servers.py      the signer
    tools/ParseAll.kt          source of the parser entry point (readable, so nobody has to trust a jar)
    tools/refresh.sh           one command: links -> profiles.json -> servers.json

## Signing with the real key

The app pins OvZbQC4HVFcbLF4ZcBE3J+vyZpp7OH9iK2TJYHhIfnQ=. The private half lives with whoever built the APK.
servers.json in this folder is signed with a throwaway demo key, so the app will REJECT it - that is correct behaviour, not a bug.

To produce the real one, either run, in this folder:

    ZTUN_KEY=/path/to/the/build/private.key ./tools/refresh.sh

or, if the build agent signs it there:

    python3 sign_servers.py sign --key private.key --profiles build/profiles.json \
        --version <a number larger than the last one> --ttl-hours 720 --out servers.json

Then verify before publishing, with the app's own verifier or by rebuilding the project and letting CloudSyncManager.ensureSeeded() read it.

## Hosting layout (nothing has been created or pushed)

Repository `ztun-servers`, one file at the root:

    servers.json

GitHub raw:   https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json
jsDelivr:     https://cdn.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json
              (purge after publishing: https://purge.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json)

Cloudflare Worker in front, bound to servers.<domain>, so the app has a mirror that does not depend on GitHub being reachable:

    addEventListener('fetch', e => e.respondWith(handle(e.request)))
    async function handle(req) {
      const upstream = 'https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json'
      const r = await fetch(upstream, { cf: { cacheTtl: 300, cacheEverything: true } })
      const h = new Headers(r.headers)
      h.set('content-type', 'application/json; charset=utf-8')
      h.set('cache-control', 'public, max-age=300')
      h.set('etag', h.get('etag') || '')
      return new Response(r.body, { status: r.status, headers: h })
    }

Checks after publishing:

    curl -sI https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json | grep -i etag
    curl -s  https://cdn.jsdelivr.net/gh/ztec-ar/ztun-servers@main/servers.json | head -c 200
    curl -sI https://servers.<domain>/servers.json | grep -iE 'cache-control|etag'

The app tries mirrors in order and keeps a last-known-good copy plus the baked-in asset list, so a blocked mirror degrades instead of bricking.

## Refreshing later

    ./tools/refresh.sh links/new-links.txt

list_version must always increase (the default is the current date+hour, which does). The app rejects a list whose version is lower than the one it already has, so never hand-edit it downward.

## Honest limits of these 38 servers

They are public, free, and someone else's machines. They die within days, their owners can see the traffic that passes through them, and nothing here says who runs them. Never put banking, work, or anything private through them.

What the encryption actually looks like across the 38, read from the parsed profiles:
- 8 Trojan: TLS on, fine.
- 4 VLESS: TLS on (5 of the links carry security=tls, one Reality).
- 12 VLESS: NO TLS layer - 8 say security=none explicitly and 4 omit the field. A VLESS tunnel without TLS puts the payload on the wire unencrypted, so those 12 are the ones to treat as unsafe on any network you do not control.
- 14 Shadowsocks: no TLS, but Shadowsocks is AEAD-encrypted by design (aes-256-gcm, chacha20-ietf-poly1305, aes-128-gcm), so the payload is encrypted.
