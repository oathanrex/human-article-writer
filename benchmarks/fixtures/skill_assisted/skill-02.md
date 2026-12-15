# HTTP caching headers I actually use

Most of my caching bugs came from one header I didn't understand, so here's the short list I keep in my head.

## Cache-Control first

For hashed assets like `app.3f9c1.js` I send `Cache-Control: public, max-age=31536000, immutable`. For the HTML page itself I use `no-cache`, which doesn't mean "don't store", it means "check with the server before reuse". That naming still trips me up.

## ETag for everything else

For API responses that change rarely, an ETag lets the browser send `If-None-Match` and get a 304 with no body. In my experience that saves more bandwidth than tuning max-age by hand, and it never serves stale data.
