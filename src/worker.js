// Root only (see run_worker_first): 301 the old workers.dev address to the custom domain; everything else is static assets.
export default {
  async fetch(request, env) {
    const u = new URL(request.url);
    if (u.hostname === "ai-news-daily.daniel-c52.workers.dev") return Response.redirect("https://ainewsdailyusa.com" + u.pathname + u.search, 301);
    return env.ASSETS.fetch(request);
  },
};
