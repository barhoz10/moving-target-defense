FROM python:3.12
# Attack tooling for the lab's red-team agent. Kept in one container so attacks
# always originate from inside the internal network (red-team.md scope rule).
#
# Why python:3.12 (full, not -alpine/-slim):
#   * Alpine's community repo has no buildable sqlmap package (the old bug).
#   * The full Debian image already ships `curl` (via buildpack-deps), so we do
#     NOT need `apt-get` at build time - handy in networks where the Debian
#     mirror is unreachable.
#   * sqlmap is a pure-Python tool available on PyPI, so pip installs it cleanly.
#
# TLS note: some CI/sandbox networks sit behind a TLS-terminating egress proxy.
# If a proxy CA is dropped next to this Dockerfile as `proxy-ca.crt` it is added
# to the trust store below; the COPY uses a glob so it is a no-op when absent
# (normal machines need nothing extra). pip then verifies against the system
# bundle in both cases - we never disable certificate verification.
COPY proxy-ca.cr[t] /usr/local/share/ca-certificates/proxy-ca.crt
RUN update-ca-certificates
RUN pip install --no-cache-dir --cert /etc/ssl/certs/ca-certificates.crt sqlmap
WORKDIR /work
CMD ["sleep", "infinity"]
