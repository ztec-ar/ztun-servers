const UPSTREAM_URL =
  "https://raw.githubusercontent.com/ztec-ar/ztun-servers/main/servers.json";
const EDGE_TTL_SECONDS = 300; // 5 minutes at Cloudflare edge

export default {
  async fetch(request, env, ctx) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405 });
    }

    const url = new URL(request.url);
    if (url.pathname !== "/servers.json") {
      return new Response("Not Found", { status: 404 });
    }

    const cache = caches.default;
    const cacheKey = new Request(UPSTREAM_URL, { method: "GET" });
    let cachedResponse = await cache.match(cacheKey);

    if (!cachedResponse) {
      const upstreamResp = await fetch(UPSTREAM_URL, {
        headers: { "User-Agent": "Ztun-Cloudflare-Mirror/1.0" },
        cf: { cacheTtl: EDGE_TTL_SECONDS, cacheEverything: true },
      });

      if (!upstreamResp.ok) {
        return new Response("Upstream unavailable", { status: 502 });
      }

      const bodyBytes = await upstreamResp.arrayBuffer();
      const digest = await crypto.subtle.digest("SHA-256", bodyBytes);
      const hexHash = [...new Uint8Array(digest)]
        .map((b) => b.toString(16).padStart(2, "0"))
        .join("");
      const strongEtag = `"${hexHash}"`;

      cachedResponse = new Response(bodyBytes, {
        status: 200,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": `public, max-age=${EDGE_TTL_SECONDS}, s-maxage=${EDGE_TTL_SECONDS}`,
          "ETag": strongEtag,
          "X-Content-Type-Options": "nosniff",
        },
      });

      ctx.waitUntil(cache.put(cacheKey, cachedResponse.clone()));
    }

    const etag = cachedResponse.headers.get("ETag");
    const ifNoneMatch = request.headers.get("If-None-Match");

    if (etag && ifNoneMatch && ifNoneMatch.replace(/^W\//, "") === etag) {
      return new Response(null, {
        status: 304,
        headers: {
          "ETag": etag,
          "Cache-Control": cachedResponse.headers.get("Cache-Control"),
        },
      });
    }

    return request.method === "HEAD"
      ? new Response(null, { status: 200, headers: cachedResponse.headers })
      : cachedResponse;
  },
};
