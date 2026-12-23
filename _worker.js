// Cloudflare Pages worker: address clean-up, moved pages, and request form proxy.
// NOTE: aios.getforgeflow.com is a frontend host and will 405 on POST.
const LEAD_UPSTREAM = "https://get-forge-flow-api.fly.dev/api/v1/public/website/lead";
const LEAD_PATH = "/api/v1/public/website/lead";
const MAIN_HOST = "sterlingblueconstruction.com";
const MAX_LEAD_BYTES = 20000;
// Pages that moved for good.
const MOVED = {
  "/services/deck-repair": "/services/deck-replacement",
  "/services/crawl-space-repair": "/services/crawl-space-encapsulation",
};

function json(status, data) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

// The page and this proxy read the same switch, so nothing reaches the CRM while the form is off.
async function formIsOn(env, url) {
  try {
    const res = await env.ASSETS.fetch(new URL("/request-form.json", url));
    return res.ok && (await res.json()).enabled === true;
  } catch (_err) {
    return false;
  }
}

async function handleLeadProxy(request, env, url) {
  if (request.method !== "POST") return json(405, { detail: "Method not allowed" });
  if (!(await formIsOn(env, url))) return json(503, { detail: "Request form is off" });

  const raw = await request.text();
  if (raw.length > MAX_LEAD_BYTES) return json(413, { detail: "Request too large" });

  let lead;
  try {
    lead = JSON.parse(raw);
  } catch (_err) {
    return json(400, { detail: "Invalid request" });
  }
  if (!lead || typeof lead !== "object" || !lead.context || typeof lead.context !== "object") {
    return json(400, { detail: "Invalid request" });
  }
  lead.context.website = "sterlingblue";

  try {
    // LEAD_UPSTREAM can be overridden for local tests only.
    const upstream = await fetch(env.LEAD_UPSTREAM || LEAD_UPSTREAM, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(lead),
    });
    return new Response(await upstream.text(), {
      status: upstream.status,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch (_err) {
    return json(502, { detail: "Could not reach the request system" });
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // One address for the site. Preview addresses (abc123.sterlingblueconstruction.pages.dev) still work.
    if (url.hostname === "www." + MAIN_HOST || url.hostname === "sterlingblueconstruction.pages.dev") {
      url.hostname = MAIN_HOST;
      url.protocol = "https:";
      return Response.redirect(url.toString(), 301);
    }

    const moved = MOVED[url.pathname.replace(/(\.html|\/)$/, "")];
    if (moved) return Response.redirect(new URL(moved + url.search, url).toString(), 301);

    if (url.pathname === LEAD_PATH) {
      return handleLeadProxy(request, env, url);
    }
    // Page source files are deployed with the folder but are not pages.
    if (url.pathname === "/tools" || url.pathname.startsWith("/tools/")) {
      const missing = await env.ASSETS.fetch(new URL("/404", url));
      return new Response(missing.body, { status: 404, headers: { "Content-Type": "text/html; charset=utf-8" } });
    }
    const page = await env.ASSETS.fetch(request);
    // Styles and scripts carry a version in their address, so browsers may keep them.
    const keep = page.status !== 200 ? 0 : /^\/(css|js)\//.test(url.pathname) && url.searchParams.has("v") ? 31536000 : /^\/(fonts|images)\//.test(url.pathname) ? 2592000 : 0;
    if (!keep) return page;
    const kept = new Response(page.body, page);
    kept.headers.set("Cache-Control", `public, max-age=${keep}`);
    return kept;
  },
};
