FROM python:3.12-alpine
# Attack tooling for the lab's red-team agent. Kept in one container so attacks
# always originate from inside the internal network (red-team.md scope rule).
RUN apk add --no-cache sqlmap curl bind-tools nmap >/dev/null
WORKDIR /work
CMD ["sleep", "infinity"]
