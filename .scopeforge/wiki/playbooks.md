# Security Playbooks & Methodology

## Web Application Reconnaissance
1. Enumerate DNS records and subdomains (Passive).
2. Check security headers (CSP, HSTS, X-Frame-Options).
3. Inspect robots.txt, sitemap.xml, and exposed API documentation (/docs, /swagger, /openapi.json).
4. Run SAST audit on supplied code fixtures.

## Vulnerability Validation
1. Formulate falsifiable hypothesis.
2. Establish baseline response (status code, body length, header diff).
3. Send controlled payload and record exact delta.
4. Record SHA256 evidence hash in `.scopeforge/evidence/`.