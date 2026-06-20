#!/usr/bin/env bash
# Provisions a small RDS Postgres instance for the medical triage backend.
# Intended for portfolio/demo use — for production, review instance sizing,
# multi-AZ, backup retention, and encryption settings with your security team.
#
# Usage:
#   ./create_rds.sh <region> <db_password> <vpc_security_group_id> <db_subnet_group_name>

set -euo pipefail

REGION="${1:?Provide AWS region}"
DB_PASSWORD="${2:?Provide a DB master password (store this securely, e.g. in Secrets Manager)}"
SECURITY_GROUP_ID="${3:?Provide the VPC security group ID allowing inbound 5432 from the backend service}"
SUBNET_GROUP="${4:?Provide the DB subnet group name (must span private subnets in at least 2 AZs)}"

aws rds create-db-instance \
  --db-instance-identifier medical-triage-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --engine-version 16.3 \
  --master-username triage_user \
  --master-user-password "$DB_PASSWORD" \
  --allocated-storage 20 \
  --vpc-security-group-ids "$SECURITY_GROUP_ID" \
  --db-subnet-group-name "$SUBNET_GROUP" \
  --db-name medical_triage \
  --backup-retention-period 7 \
  --no-publicly-accessible \
  --storage-encrypted \
  --region "$REGION"

echo "==> RDS instance creation initiated. Check status with:"
echo "    aws rds describe-db-instances --db-instance-identifier medical-triage-db --region $REGION"
echo ""
echo "Once available, store the connection string in Secrets Manager:"
echo "    aws secretsmanager create-secret --name medical-triage/database-url \\"
echo "      --secret-string 'postgresql://triage_user:${DB_PASSWORD}@<RDS_ENDPOINT>:5432/medical_triage' \\"
echo "      --region $REGION"
