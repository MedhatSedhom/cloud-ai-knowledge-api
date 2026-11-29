#!/bin/bash
set -euxo pipefail
dnf install -y docker
systemctl enable --now docker

aws ecr get-login-password --region ${region} | docker login --username AWS --password-stdin ${registry}

docker run -d --name knowledge-api --restart unless-stopped \
  -p 8000:8000 \
  -e S3_BUCKET=${bucket} \
  -v /opt/knowledge-data:/data \
  --log-driver awslogs \
  --log-opt awslogs-region=${region} \
  --log-opt awslogs-group=${log_group} \
  ${image}
