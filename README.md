# Futubiz admin visual preview

This is an isolated, non-operational static preview based on the sign-in visual style in the separate authentication starter. It does **not** copy the original auth code, configuration, SDK bundle, MFA enrollment surface, tests, or migrations. The source directory remains unchanged.

## Safety boundary

- No credential/MFA inputs or forms; no controls accept typing.
- No JavaScript, external dependencies, network/API requests, storage, cookies, or data collection.
- No customer records, money, payment handling, wallet actions, or operational admin features.
- This is not a live login, not an authorization boundary, and must not be presented as one.
- No deployment or remote repository was created by preparing this directory.

## Verify locally

From this directory run:

```sh
python3 verify_preview.py
```

The check fails closed if required assets/headers are missing, active form or script elements appear, external/runtime URLs or sensitive configuration patterns appear in the served files, or required security directives are absent.

## Render static-site headers

`site/_headers` records the requested static-host header set. **Render does not apply `_headers` files**; its headers are configured through Render settings or Blueprint configuration. `render.yaml` therefore carries the same response headers for a Render static site, with `site` as the publish directory and the verification script as the build command. If deploying later, use this directory as the Blueprint/repository root and review the service settings and headers before deployment. This task did not deploy anything.

The CSP denies scripts and all outbound connections, allows only the local stylesheet, blocks framing, and disallows forms. HSTS is emitted as a response header and only takes effect over HTTPS.
