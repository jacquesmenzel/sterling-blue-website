// Cloudflare Pages worker: address clean-up, chat proxy, and request form proxy.
// NOTE: aios.getforgeflow.com is a frontend host and will 405 on POST.
const CHAT_UPSTREAM = "https://get-forge-flow-api.fly.dev/api/v1/website-chat/message";
const LEAD_UPSTREAM = "https://get-forge-flow-api.fly.dev/api/v1/public/website/lead";
const LEAD_PATH = "/api/v1/public/website/lead";
const MAIN_HOST = "sterlingblueconstruction.com";
const MAX_LEAD_BYTES = 20000;

function json(status, data) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

async function handleChatProxy(request) {
  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
      },
    });
  }

  if (request.method !== "POST") {
    return json(405, { detail: "Method not allowed" });
  }

  const upstream = await fetch(CHAT_UPSTREAM, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: await request.text(),
  });

  const body = await upstream.text();
  return new Response(body, {
    status: upstream.status,
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
      "Access-Control-Allow-Origin": "*",
    },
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

    if (url.pathname === "/api/v1/website-chat/message") {
      return handleChatProxy(request);
    }
    if (url.pathname === LEAD_PATH) {
      return handleLeadProxy(request, env, url);
    }
    // Page source files are deployed with the folder but are not pages.
    if (url.pathname === "/tools" || url.pathname.startsWith("/tools/")) {
      const missing = await env.ASSETS.fetch(new URL("/404", url));
      return new Response(missing.body, { status: 404, headers: { "Content-Type": "text/html; charset=utf-8" } });
    }
    return env.ASSETS.fetch(request);
  },
};
