FROM python:3.12-alpine
WORKDIR /app
COPY proxy.py /app/proxy.py
# stdlib only - no pip install needed
EXPOSE 8080
CMD ["python", "proxy.py"]
