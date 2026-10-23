//! A Rust server reading what the platform hands it.
//!
//! There is no bootstrap file for Rust on Vallic Cloud: an application reads
//! the environment directly. The names worth knowing:
//!
//!   PORT                what to listen on — bind this, not a port of your choosing
//!   DATABASE_URL        one connection string, postgresql://…
//!   REDIS_HOST          the cache, when the stack runs one — with REDIS_PORT
//!   VALLIC_PRIVATE_DIR  a directory that outlives every release — where uploads go
//!   VALLIC_LOG_DIR      where log files go, if you write any, to be collected
//!
//! One binary, three commands, because the machine that runs it has the
//! binary and no cargo:
//!
//!   bin/server            serves — what the image starts
//!   bin/server migrate    applies migrations/ — a deploy step
//!   bin/server sanitize   scrubs people out of a copied database
//!
//! https://docs.vallic.com/framework-node#rust
use std::env;
use std::error::Error;
use std::time::Duration;

use axum::Router;
use axum::extract::State;
use axum::http::{StatusCode, header};
use axum::response::IntoResponse;
use axum::routing::get;
use sqlx::PgPool;
use sqlx::postgres::PgPoolOptions;
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("DATABASE_URL").map_err(|_| "DATABASE_URL is not set")?;

    match env::args().nth(1).as_deref() {
        None => serve(&url).await,
        Some("migrate") => migrate(&url).await,
        Some("sanitize") => sanitize(&url).await,
        Some(other) => Err(format!("no command {other}: none, migrate or sanitize").into()),
    }
}

async fn serve(url: &str) -> Result<(), Box<dyn Error>> {
    // Connected on first use, so the process answers whatever the database is
    // doing, and the health check says which.
    let pool = PgPoolOptions::new()
        .acquire_timeout(Duration::from_secs(3))
        .connect_lazy(url)?;

    let app = Router::new()
        .route("/healthz", get(healthz))
        .route("/", get(index))
        .with_state(pool);

    // On every interface, not localhost: the proxy reaches the process across
    // the container boundary.
    let port: u16 = env::var("PORT").unwrap_or_else(|_| "8080".into()).parse()?;
    let listener = TcpListener::bind(("0.0.0.0", port)).await?;
    println!("listening on {port}");

    // Deploys and restarts stop the process; finish what is in flight.
    axum::serve(listener, app).with_graceful_shutdown(stopped()).await?;
    Ok(())
}

async fn stopped() {
    let mut terminate = signal(SignalKind::terminate()).expect("SIGTERM can be handled");
    tokio::select! {
        _ = terminate.recv() => {}
        _ = tokio::signal::ctrl_c() => {}
    }
}

/// What the deploy waits for (health.path). It asks the database: a check
/// that passes because the process is alive is a green tick that means
/// nothing.
async fn healthz(State(pool): State<PgPool>) -> impl IntoResponse {
    let no_store = [(header::CACHE_CONTROL, "no-store")];
    match sqlx::query("SELECT 1").execute(&pool).await {
        Ok(_) => (StatusCode::OK, no_store, "ok\n"),
        Err(_) => (StatusCode::SERVICE_UNAVAILABLE, no_store, "database unreachable\n"),
    }
}

async fn index() -> String {
    let environment = env::var("VALLIC_ENVIRONMENT").unwrap_or_else(|_| "a laptop".into());
    format!("Hello from {environment}\n")
}

/// Applies migrations/, which the build compiled into the binary.
async fn migrate(url: &str) -> Result<(), Box<dyn Error>> {
    let pool = PgPool::connect(url).await?;
    sqlx::migrate!().run(&pool).await?;
    println!("migrated");
    Ok(())
}

/// Scrubs people out of a database that arrived from somewhere else.
///
/// Called from .vallic/commands/sanitization.yml, which the platform runs
/// after a copy or a restore into staging or development — never on
/// production.
///
/// https://docs.vallic.com/backup-storage#sanitising-what-arrives
async fn sanitize(url: &str) -> Result<(), Box<dyn Error>> {
    if env::var("VALLIC_ENVIRONMENT_TYPE").as_deref() == Ok("production") {
        return Err("refusing to sanitise production".into());
    }

    let pool = PgPool::connect(url).await?;
    // Your own tables that hold people; this one is an example. A failing
    // statement exits non-zero, which stops the rest and fails the task.
    for statement in ["UPDATE users SET email = 'user' || id || '@example.test'"] {
        sqlx::query(statement).execute(&pool).await?;
    }

    println!("sanitised");
    Ok(())
}
