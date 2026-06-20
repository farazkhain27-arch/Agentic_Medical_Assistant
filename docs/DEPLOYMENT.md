# Deployment guide — AWS ECS Fargate

This mirrors the deployment pattern used in the NOC Agentic AI project: Dockerized
services on ECS Fargate, behind an Application Load Balancer, with RDS for storage and
Secrets Manager for credentials.

## Prerequisites

- AWS CLI configured with credentials that can manage ECS, ECR, RDS, Secrets Manager, IAM
- Docker installed locally
- A VPC with at least 2 private subnets (for ECS tasks + RDS) and 2 public subnets
  (for the ALB), across 2 availability zones
- An ECR repository access policy / IAM role for ECS task execution (`ecsTaskExecutionRole`)

## Step 1 — Provision the database

```bash
cd deployment
./create_rds.sh me-south-1 <a-strong-password> sg-xxxxxxxx <db-subnet-group-name>
```

Wait for the instance to become available:

```bash
aws rds describe-db-instances --db-instance-identifier medical-triage-db --region me-south-1
```

Store the connection string in Secrets Manager:

```bash
aws secretsmanager create-secret \
  --name medical-triage/database-url \
  --secret-string "postgresql://triage_user:<password>@<rds-endpoint>:5432/medical_triage" \
  --region me-south-1
```

If you want the real LLM extraction agent (not just the keyword fallback), also store
your Anthropic API key:

```bash
aws secretsmanager create-secret \
  --name medical-triage/anthropic-api-key \
  --secret-string "sk-ant-..." \
  --region me-south-1
```

## Step 2 — Build and push Docker images

```bash
cd deployment
./build_and_push.sh <your-account-id> me-south-1 https://api.your-domain.example.com
```

This builds both images and pushes them to ECR. The frontend's API base URL is baked
in at build time (Vite env vars are compile-time, not runtime) — make sure you pass the
real public backend URL you'll use in production.

## Step 3 — Create the ECS cluster (if it doesn't exist)

```bash
aws ecs create-cluster --cluster-name medical-triage-cluster --region me-south-1
```

## Step 4 — Set up the Application Load Balancer

1. Create an ALB in your public subnets.
2. Create two target groups: one for the backend (port 8000, health check path `/health`)
   and one for the frontend (port 80, health check path `/`).
3. Create listener rules — typically path-based, e.g. `/api/*` → backend target group,
   everything else → frontend target group. Adjust the frontend's `VITE_API_BASE_URL`
   accordingly if you use a path-based split instead of separate subdomains.

## Step 5 — Register task definitions

Edit `deployment/ecs/backend-task-definition.json` and
`deployment/ecs/frontend-task-definition.json`, replacing `ACCOUNT_ID`, `REGION`, and
the placeholder ARNs with your actual values. Then:

```bash
aws ecs register-task-definition --cli-input-json file://deployment/ecs/backend-task-definition.json --region me-south-1
aws ecs register-task-definition --cli-input-json file://deployment/ecs/frontend-task-definition.json --region me-south-1
```

## Step 6 — Create the ECS services

Edit `deployment/ecs/service-definitions.json` with your actual subnet IDs, security
group IDs, and target group ARNs. Then create each service (split the combined file into
two separate JSON files matching `aws ecs create-service --cli-input-json` format, one
per service):

```bash
aws ecs create-service --cli-input-json file://backend-service.json --region me-south-1
aws ecs create-service --cli-input-json file://frontend-service.json --region me-south-1
```

## Step 7 — Verify

```bash
aws ecs describe-services --cluster medical-triage-cluster \
  --services medical-triage-backend-svc medical-triage-frontend-svc --region me-south-1
```

Check the ALB DNS name and confirm both target groups report healthy targets in the EC2
console (Target Groups view), then visit the frontend URL.

## Updating a deployed service (CI/CD-style redeploy)

```bash
# After pushing new images with the same :latest tag:
aws ecs update-service --cluster medical-triage-cluster \
  --service medical-triage-backend-svc --force-new-deployment --region me-south-1

aws ecs update-service --cluster medical-triage-cluster \
  --service medical-triage-frontend-svc --force-new-deployment --region me-south-1
```

## Database migrations

This prototype calls `Base.metadata.create_all()` on startup for simplicity. For a real
deployment, switch to Alembic migrations (already in `requirements.txt`) so schema
changes are versioned and reversible:

```bash
cd backend
alembic init alembic   # one-time setup
# configure alembic.ini + env.py to point at app.models.database.Base
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## Cost notes (for a portfolio demo, not production sizing)

- `db.t3.micro` RDS + 2x Fargate tasks at 0.5 vCPU/1GB (backend) and 0.25 vCPU/0.5GB
  (frontend) is enough to demo this comfortably and stays within or close to AWS free
  tier / low-cost ranges for a short-lived demo. Scale `desiredCount` and instance sizes
  up only if you're actually load-testing or running a real pilot.
- Remember to tear down (`aws ecs delete-service`, `aws rds delete-db-instance`,
  deregister task definitions) when you're done demoing, to avoid ongoing charges.
