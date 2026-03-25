# AWS Deployment Guide

## Architecture

- EC2 instance for running the FastAPI application
- React frontend built with Vite and served as static files
- Amazon RDS MySQL instance for persistent database storage
- Optional Nginx reverse proxy in front of Uvicorn
- Optional Amazon SNS, SES, or Twilio integration for real alerts

## 1. Launch infrastructure

1. Create an EC2 instance with Ubuntu or Amazon Linux.
2. Create an RDS MySQL instance.
3. Place EC2 and RDS in the same VPC.
4. Configure the RDS security group to allow inbound MySQL traffic from the EC2 security group only.
5. Configure the EC2 security group to allow ports `22`, `80`, and `443`.

## 2. Connect to EC2 and install runtime packages

Ubuntu example:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx
```

## 3. Upload the project

You can use Git, SCP, or ZIP upload. Then move into the project directory:

```bash
cd /home/ubuntu/rag_project
```

## 4. Create environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update `.env` with the RDS endpoint:

```env
DATABASE_URL=mysql+pymysql://admin:password@your-rds-endpoint:3306/banking_assistant
```

## 5. Run a production Uvicorn service

Create `/etc/systemd/system/banking-assistant.service`:

```ini
[Unit]
Description=AI Powered Banking Assistant
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/rag_project
Environment="PATH=/home/ubuntu/rag_project/.venv/bin"
ExecStart=/home/ubuntu/rag_project/.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable banking-assistant
sudo systemctl start banking-assistant
sudo systemctl status banking-assistant
```

## 6. Build the frontend

```bash
cd /home/ubuntu/rag_project/frontend
cp .env.example .env
echo "VITE_API_BASE_URL=http://your-domain-or-ec2-public-ip/api" > .env
npm install
npm run build
```

This creates static files in `frontend/dist`.

## 7. Configure Nginx reverse proxy

Example `/etc/nginx/sites-available/banking-assistant`:

```nginx
server {
    listen 80;
    server_name your-domain-or-ec2-public-ip;

    root /home/ubuntu/rag_project/frontend/dist;
    index index.html;

    location / {
        try_files $uri /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/banking-assistant /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## 8. Production improvements

- Add HTTPS with Certbot
- Store secrets in AWS Systems Manager Parameter Store or AWS Secrets Manager
- Replace alert placeholders with SES, SNS, or Twilio integrations
- Add CloudWatch logs and alarms
- Add a CI/CD pipeline using GitHub Actions or CodePipeline
