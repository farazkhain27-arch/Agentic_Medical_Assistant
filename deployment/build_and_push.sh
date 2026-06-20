#!/usr/bin/env bash
# Builds backend + frontend Docker images and pushes them to ECR.
#
# Usage:
#   ./build_and_push.sh <aws_account_id> <aws_region> <frontend_api_url>
#
# Example:
#   ./build_and_push.sh 123456789012 me-south-1 https://api.medical-triage.example.com

set -euo pipefail

ACCOUNT_ID="${1:?Provide AWS account ID as first argument}"
REGION="${2:?Provide AWS region as second argument (e.g. me-south-1 for Bahrain, closest to KSA)}"
FRONTEND_API_URL="${3:?Provide the public backend API URL the frontend should call}"

ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"
BACKEND_REPO="medical-triage-backend"
FRONTEND_REPO="medical-triage-frontend"

echo "==> Logging into ECR ($ECR_REGISTRY)"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"

echo "==> Ensuring ECR repositories exist"
aws ecr describe-repositories --repository-names "$BACKEND_REPO" --region "$REGION" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "$BACKEND_REPO" --region "$REGION"
aws ecr describe-repositories --repository-names "$FRONTEND_REPO" --region "$REGION" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "$FRONTEND_REPO" --region "$REGION"

echo "==> Building backend image"
docker build -t "${ECR_REGISTRY}/${BACKEND_REPO}:latest" ./backend

echo "==> Building frontend image (API base URL baked in: ${FRONTEND_API_URL})"
docker build \
  --build-arg VITE_API_BASE_URL="$FRONTEND_API_URL" \
  -t "${ECR_REGISTRY}/${FRONTEND_REPO}:latest" \
  ./frontend

echo "==> Pushing backend image"
docker push "${ECR_REGISTRY}/${BACKEND_REPO}:latest"

echo "==> Pushing frontend image"
docker push "${ECR_REGISTRY}/${FRONTEND_REPO}:latest"

echo "==> Done. Images pushed:"
echo "    ${ECR_REGISTRY}/${BACKEND_REPO}:latest"
echo "    ${ECR_REGISTRY}/${FRONTEND_REPO}:latest"
echo ""
echo "Next: update the image URIs in deployment/ecs/*-task-definition.json,"
echo "register the task definitions, and update the ECS services to pick up"
echo "the new images (see docs/DEPLOYMENT.md)."
