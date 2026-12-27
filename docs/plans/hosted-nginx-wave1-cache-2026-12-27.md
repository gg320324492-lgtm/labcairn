# Hosted nginx: compression and immutable asset caching (W1-C4)

**Status:** repository-side configuration and verification steps. The production
server is not modified by this change; the operator applies the snippet below
during the next deployment window.

The service itself now serves the built workbench with:

- `Cache-Control: public, max-age=31536000, immutable` for hashed files under
  `/assets/`;
- `Cache-Control: no-cache` for `index.html` and every other non-hashed file;
- gzip for compressible text assets when the client sends
  `Accept-Encoding: gzip`, with a gzip-specific `ETag` and `Vary: Accept-Encoding`;
- `304 Not Modified` with zero body bytes for a matching `If-None-Match`.

The nginx layer below makes the same contract explicit at the edge and enables
gzip as a backstop for any response the application did not compress. It keeps
the existing TLS, origin-header forwarding and event-stream rules from
`docs/plans/hosted-deployment-execution-plan-2026-12-15.md` §10.

## Snippet

Add the `gzip` directives to the `server` block (or the enclosing `http`
block), and replace the existing `location /` and `location /events/stream`
blocks with the locations below. `<domain>` and the certificate paths are the
deployment's own.

```nginx
server {
    listen 443 ssl http2;
    server_name <domain>;

    ssl_certificate     <certificate-path>;
    ssl_certificate_key <private-key-path>;
    ssl_protocols TLSv1.2 TLSv1.3;

    # The application already gzips compressible assets; nginx gzips any
    # response that arrives identity-encoded and adds Vary: Accept-Encoding.
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_min_length 256;
    gzip_types
        text/plain
        text/css
        application/javascript
        text/javascript
        application/json
        image/svg+xml
        application/xml;

    # Hashed assets: immutable for a year. No `always`: a 404 must not be
    # cached as immutable.
    location /assets/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_hide_header Cache-Control;
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    # The shell revalidates on every load so a deploy is seen immediately.
    location = / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_hide_header Cache-Control;
        add_header Cache-Control "no-cache";
    }

    location = /index.html {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_hide_header Cache-Control;
        add_header Cache-Control "no-cache";
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
    }

    location /events/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Origin $http_origin;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
    }
}
```

`proxy_hide_header Cache-Control` followed by `add_header Cache-Control ...`
keeps one header rather than two. `add_header` without `always` applies to
successful and not-modified responses, not to a 404, so a missing asset is not
cached for a year.

## Apply and verify

```bash
# 1. Edit the site configuration, then validate and reload.
sudo nginx -t
sudo systemctl reload nginx

# 2. The shell revalidates and is gzipped.
curl -sS -D - -o /dev/null -H 'Accept-Encoding: gzip' https://<domain>/

# 3. A hashed asset is immutable and gzipped.
ASSET=$(curl -sS https://<domain>/ | grep -o '/assets/index-[^"]*\.js' | head -1)
curl -sS -D - -o /dev/null -H 'Accept-Encoding: gzip' "https://<domain>${ASSET}"

# 4. The gzip validator returns 304 with zero bytes.
ETAG=$(curl -sSI -H 'Accept-Encoding: gzip' "https://<domain>${ASSET}" \
  | awk 'tolower($1)=="etag:" {print $2}' | tr -d '\r')
curl -sS -o /dev/null -w '%{http_code} %{size_download}\n' \
  -H 'Accept-Encoding: gzip' -H "If-None-Match: ${ETAG}" "https://<domain>${ASSET}"

# 5. First-load size: gzip vs identity (expected about 155 KB vs 597 KB).
curl -sS -o /dev/null -w 'gzip %{size_download}\n' \
  -H 'Accept-Encoding: gzip' "https://<domain>${ASSET}"
curl -sS -o /dev/null -w 'identity %{size_download}\n' \
  -H 'Accept-Encoding: identity' "https://<domain>${ASSET}"

# 6. A missing asset is 404 and is not marked immutable.
curl -sS -D - -o /dev/null "https://<domain>/assets/missing.js"
```

Expected headers:

- `/` and `/index.html`: `Cache-Control: no-cache`, `Content-Encoding: gzip`
  (when accepted), `Vary: Accept-Encoding`.
- `/assets/index-*.js` and `/assets/index-*.css`:
  `Cache-Control: public, max-age=31536000, immutable`,
  `Content-Encoding: gzip` (when accepted), `Vary: Accept-Encoding`.
- Conditional request with the gzip `ETag`: `304`, `0` body bytes, and the
  same `Cache-Control` and `Vary`.
- Missing asset: `404` without `immutable`.

## Rollback

Remove the `gzip` directives and restore the previous `location /` and
`location /events/stream` blocks, then run `nginx -t` and
`systemctl reload nginx`. Roll back immediately if the shell serves stale HTML
after a deploy, if a hashed asset returns 404, or if a 404 response carries an
immutable cache header.
