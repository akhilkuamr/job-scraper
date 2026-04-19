#!/bin/bash
# deploy.sh — Build Lambda zip and deploy via Terraform
set -e

echo "🔨 Building Lambda deployment package..."

# 1. Create clean build dir
rm -rf build lambda_package.zip
mkdir build

# 2. Install dependencies into build dir
pip install -r requirements.txt -t build/ --quiet

# 3. Copy source code
cp lambda_handler.py config.py build/
cp -r scrapers notifiers utils build/

# 4. Zip it up
cd build
zip -r ../lambda_package.zip . -x "*.pyc" -x "*/__pycache__/*" > /dev/null
cd ..

echo "✅ Lambda package: lambda_package.zip ($(du -sh lambda_package.zip | cut -f1))"

# 5. Terraform deploy
echo ""
echo "🚀 Deploying infrastructure with Terraform..."
cd terraform

if [ ! -f terraform.tfvars ]; then
  echo ""
  echo "⚠️  No terraform.tfvars found. Creating one..."
  echo "Please fill in the values below:"
  echo ""
  read -p "Alert email: " ALERT_EMAIL
  read -p "From email (SES verified): " FROM_EMAIL
  read -p "Alert phone (E.164, e.g. +19409997989): " PHONE
  read -p "Twilio Account SID: " TWILIO_SID
  read -p "Twilio Auth Token: " TWILIO_TOKEN
  read -p "Twilio From Number: " TWILIO_FROM
  read -p "LinkedIn email: " LI_EMAIL
  read -sp "LinkedIn password: " LI_PASS
  echo ""

  cat > terraform.tfvars <<EOF
alert_email        = "$ALERT_EMAIL"
from_email         = "$FROM_EMAIL"
alert_phone_number = "$PHONE"
twilio_account_sid = "$TWILIO_SID"
twilio_auth_token  = "$TWILIO_TOKEN"
twilio_from_number = "$TWILIO_FROM"
linkedin_email     = "$LI_EMAIL"
linkedin_password  = "$LI_PASS"
EOF
  echo "✅ terraform.tfvars created"
fi

terraform init -upgrade
terraform plan -out=tfplan
terraform apply tfplan

echo ""
echo "✅ Deployed! Your job scraper is live."
echo ""
terraform output
