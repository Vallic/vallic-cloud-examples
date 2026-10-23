// A Bun server reading what the platform hands it.
//
// There is no bootstrap file for Bun on Vallic Cloud: an application reads
// the environment directly. The names worth knowing:
//
//   PORT                what to listen on — Bun.serve reads it when given no port
//   DATABASE_URL        one connection string, postgresql://… — Bun.sql reads it on its own
//   REDIS_HOST          the cache, when the stack runs one — with REDIS_PORT
//   VALLIC_PRIVATE_DIR  a directory that outlives every release — where uploads go
//   VALLIC_LOG_DIR      where log files go, if you write any, to be collected
//
// https://docs.vallic.com/stack-bun
import { sql } from "bun";

// No port and no hostname: Bun.serve listens on PORT, on every address. The
// proxy reaches the process across the container boundary, and 127.0.0.1
// inside a container is reachable by nothing.
const server = Bun.serve({
  routes: {
    // What the deploy waits for (health.path). It asks the database: a check
    // that passes because the process is alive is a green tick that means
    // nothing.
    "/healthz": async () => {
      try {
        await sql`SELECT 1`;
        return new Response("ok\n", { headers: { "Cache-Control": "no-store" } });
      } catch {
        return new Response("database unreachable\n", { status: 503 });
      }
    },
    "/": () => new Response(`Hello from ${process.env.VALLIC_ENVIRONMENT ?? "a laptop"}\n`),
  },
  fetch: () => new Response("Not found\n", { status: 404 }),
});

console.log(`listening on ${server.port}`);

// Deploys and restarts stop the process; finish what is in flight.
process.on("SIGTERM", async () => {
  await server.stop();
  await sql.close();
});
