// Routes in the browser. /about has no file behind it: nginx answers it with
// index.html (NGINX_HTML_FALLBACK in vallic.yaml), and this draws the page.
const pages = {
  '/': 'Built by Vite, served by nginx, with nothing running behind it.',
  '/about': 'A path with no file, drawn in the browser.',
};

function draw() {
  document.querySelector('#app').textContent = pages[location.pathname] ?? 'Not found.';
}

document.addEventListener('click', (event) => {
  const link = event.target.closest('a');
  if (link && link.origin === location.origin) {
    event.preventDefault();
    history.pushState(null, '', link.pathname);
    draw();
  }
});

window.addEventListener('popstate', draw);
draw();
