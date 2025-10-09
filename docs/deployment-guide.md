# Camel-Edge 部署与运维指南

## 目录
1. [部署环境要求](#1-部署环境要求)
2. [本地部署](#2-本地部署)
3. [Docker 部署](#3-docker-部署)
4. [Kubernetes 部署](#4-kubernetes-部署)
5. [云平台部署](#5-云平台部署)
6. [监控与日志](#6-监控与日志)
7. [安全配置](#7-安全配置)
8. [性能优化](#8-性能优化)
9. [备份与恢复](#9-备份与恢复)
10. [故障处理](#10-故障处理)

## 1. 部署环境要求

### 1.1 硬件要求

**最低配置：**
- CPU：2 核心
- 内存：4GB RAM
- 存储：20GB 可用空间
- 网络：稳定的互联网连接

**推荐配置：**
- CPU：4 核心或更多
- 内存：8GB RAM 或更多
- 存储：50GB SSD
- 网络：高速互联网连接

**生产环境：**
- CPU：8 核心或更多
- 内存：16GB RAM 或更多
- 存储：100GB SSD
- 网络：企业级网络连接

### 1.2 软件要求

**基础环境：**
- Python 3.8+
- pip 21.0+
- Git 2.0+

**可选依赖：**
- Docker 20.10+
- Docker Compose 2.0+
- Kubernetes 1.20+

**操作系统支持：**
- Ubuntu 18.04+
- CentOS 7+
- RHEL 7+
- macOS 10.15+
- Windows 10+

## 2. 本地部署

### 2.1 开发环境部署

```bash
# 1. 克隆代码仓库
git clone https://github.com/your-org/camel-edge.git
cd camel-edge

# 2. 创建虚拟环境
python3 -m venv camel-edge-env
source camel-edge-env/bin/activate  # Linux/macOS
# camel-edge-env\Scripts\activate   # Windows

# 3. 安装依赖
pip install -e .[dev,yaml]

# 4. 验证安装
camle --help
python -c "from camle_edge import Agent, Workflow; print('安装成功')"
```

### 2.2 生产环境配置

```bash
# 1. 创建系统用户
sudo useradd -r -s /bin/false camel-edge
sudo mkdir -p /opt/camel-edge
sudo chown camel-edge:camel-edge /opt/camel-edge

# 2. 安装应用
sudo -u camel-edge bash << 'EOF'
cd /opt/camel-edge
git clone https://github.com/your-org/camel-edge.git .
python3 -m venv venv
source venv/bin/activate
pip install -e .[yaml]
EOF

# 3. 创建目录结构
sudo -u camel-edge mkdir -p /opt/camel-edge/{workflows,runs,logs,config}
```

### 2.3 环境变量配置

```bash
# /opt/camel-edge/.env
# 基础配置
CAMEL_EDGE_HOME=/opt/camel-edge
CAMEL_EDGE_LOG_LEVEL=INFO
CAMEL_EDGE_RUNS_DIR=/opt/camel-edge/runs
CAMEL_EDGE_CONFIG_DIR=/opt/camel-edge/config

# AI 服务配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_BASE_URL=https://api.openai.com
GEMINI_API_KEY=your-gemini-api-key
ZHIPU_API_KEY=your-zhipu-api-key
KIMI_API_KEY=your-kimi-api-key

# 性能配置
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=30
MAX_RETRIES=3

# 安全配置
ENABLE_API_KEY_ROTATION=true
API_KEY_ROTATION_INTERVAL=86400
```

### 2.4 系统服务配置

```ini
# /etc/systemd/system/camel-edge.service
[Unit]
Description=Camel-Edge Workflow Service
After=network.target

[Service]
Type=simple
User=camel-edge
Group=camel-edge
WorkingDirectory=/opt/camel-edge
Environment=PATH=/opt/camel-edge/venv/bin
EnvironmentFile=/opt/camel-edge/.env
ExecStart=/opt/camel-edge/venv/bin/python -m camel_edge.cli
Restart=always
RestartSec=10

# 日志配置
StandardOutput=journal
StandardError=journal
SyslogIdentifier=camel-edge

# 安全配置
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/camel-edge/runs /opt/camel-edge/logs

[Install]
WantedBy=multi-user.target
```

```bash
# 启用和启动服务
sudo systemctl daemon-reload
sudo systemctl enable camel-edge
sudo systemctl start camel-edge
sudo systemctl status camel-edge
```

## 3. Docker 部署

### 3.1 Dockerfile

```dockerfile
# Dockerfile
FROM python:3.9-slim

# 设置标签
LABEL maintainer="your-team@company.com"
LABEL version="0.1.0"
LABEL description="Camel-Edge Workflow Engine"

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 创建应用用户
RUN useradd --create-home --shell /bin/bash camel-edge

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 安装应用
RUN pip install -e .[yaml]

# 创建必要目录
RUN mkdir -p /app/runs /app/logs /app/config \
    && chown -R camel-edge:camel-edge /app

# 切换到应用用户
USER camel-edge

# 设置入口点
ENTRYPOINT ["python", "-m", "camle_edge.cli"]
CMD ["--help"]

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from camle_edge import Agent; print('OK')" || exit 1
```

### 3.2 Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  camel-edge:
    build: .
    container_name: camel-edge
    restart: unless-stopped

    volumes:
      - ./workflows:/app/workflows:ro
      - ./runs:/app/runs
      - ./logs:/app/logs
      - ./config:/app/config:ro

    environment:
      - CAMEL_EDGE_LOG_LEVEL=INFO
      - CAMEL_EDGE_RUNS_DIR=/app/runs
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - MAX_CONCURRENT_REQUESTS=10
      - REQUEST_TIMEOUT=30

    networks:
      - camel-edge-network

    healthcheck:
      test: ["CMD", "python", "-c", "from camle_edge import Agent; print('OK')"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

    # 资源限制
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G

  # 可选：Redis 缓存
  redis:
    image: redis:7-alpine
    container_name: camel-edge-redis
    restart: unless-stopped
    volumes:
      - redis_data:/data
    networks:
      - camel-edge-network
    command: redis-server --appendonly yes

  # 可选：Nginx 反向代理
  nginx:
    image: nginx:alpine
    container_name: camel-edge-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    networks:
      - camel-edge-network
    depends_on:
      - camel-edge

volumes:
  redis_data:

networks:
  camel-edge-network:
    driver: bridge
```

### 3.3 环境变量文件

```bash
# .env
# AI 服务密钥
OPENAI_API_KEY=your-openai-api-key
OPENAI_BASE_URL=https://api.openai.com
GEMINI_API_KEY=your-gemini-api-key
ZHIPU_API_KEY=your-zhipu-api-key
KIMI_API_KEY=your-kimi-api-key

# 应用配置
CAMEL_EDGE_LOG_LEVEL=INFO
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=30
MAX_RETRIES=3

# 安全配置
ENABLE_SSL=true
SSL_CERT_PATH=/etc/nginx/ssl/cert.pem
SSL_KEY_PATH=/etc/nginx/ssl/key.pem
```

### 3.4 部署命令

```bash
# 构建和启动
docker-compose up -d

# 查看日志
docker-compose logs -f camel-edge

# 扩展服务
docker-compose up -d --scale camel-edge=3

# 停止服务
docker-compose down

# 清理资源
docker-compose down -v --remove-orphans
```

## 4. Kubernetes 部署

### 4.1 命名空间和配置

```yaml
# namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: camel-edge
  labels:
    name: camel-edge
---
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: camel-edge-config
  namespace: camel-edge
data:
  CAMEL_EDGE_LOG_LEVEL: "INFO"
  CAMEL_EDGE_RUNS_DIR: "/app/runs"
  MAX_CONCURRENT_REQUESTS: "10"
  REQUEST_TIMEOUT: "30"
  MAX_RETRIES: "3"
---
# secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: camel-edge-secrets
  namespace: camel-edge
type: Opaque
data:
  OPENAI_API_KEY: <base64-encoded-key>
  GEMINI_API_KEY: <base64-encoded-key>
  ZHIPU_API_KEY: <base64-encoded-key>
  KIMI_API_KEY: <base64-encoded-key>
```

### 4.2 持久化存储

```yaml
# pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: camel-edge-runs-pvc
  namespace: camel-edge
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 100Gi
  storageClassName: standard
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: camel-edge-logs-pvc
  namespace: camel-edge
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 10Gi
  storageClassName: standard
```

### 4.3 部署配置

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: camel-edge
  namespace: camel-edge
  labels:
    app: camel-edge
spec:
  replicas: 3
  selector:
    matchLabels:
      app: camel-edge
  template:
    metadata:
      labels:
        app: camel-edge
    spec:
      containers:
      - name: camel-edge
        image: camel-edge:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 8000
        env:
        - name: CAMEL_EDGE_LOG_LEVEL
          valueFrom:
            configMapKeyRef:
              name: camel-edge-config
              key: CAMEL_EDGE_LOG_LEVEL
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: camel-edge-secrets
              key: OPENAI_API_KEY
        - name: GEMINI_API_KEY
          valueFrom:
            secretKeyRef:
              name: camel-edge-secrets
              key: GEMINI_API_KEY
        envFrom:
        - configMapRef:
            name: camel-edge-config
        volumeMounts:
        - name: runs-volume
          mountPath: /app/runs
        - name: logs-volume
          mountPath: /app/logs
        - name: workflows-volume
          mountPath: /app/workflows
          readOnly: true
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: runs-volume
        persistentVolumeClaim:
          claimName: camel-edge-runs-pvc
      - name: logs-volume
        persistentVolumeClaim:
          claimName: camel-edge-logs-pvc
      - name: workflows-volume
        configMap:
          name: camel-edge-workflows
```

### 4.4 服务配置

```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: camel-edge-service
  namespace: camel-edge
spec:
  selector:
    app: camel-edge
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP
---
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: camel-edge-ingress
  namespace: camel-edge
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
  - hosts:
    - camel-edge.example.com
    secretName: camel-edge-tls
  rules:
  - host: camel-edge.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: camel-edge-service
            port:
              number: 80
```

### 4.5 水平自动扩缩容

```yaml
# hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: camel-edge-hpa
  namespace: camel-edge
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: camel-edge
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### 4.6 部署命令

```bash
# 应用配置
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f pvc.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl apply -f ingress.yaml
kubectl apply -f hpa.yaml

# 查看状态
kubectl get pods -n camel-edge
kubectl get services -n camel-edge
kubectl get hpa -n camel-edge

# 查看日志
kubectl logs -f deployment/camel-edge -n camel-edge

# 扩展副本
kubectl scale deployment camel-edge --replicas=5 -n camel-edge
```

## 5. 云平台部署

### 5.1 AWS 部署

#### 5.1.1 ECS 部署

```yaml
# ecs-task-definition.json
{
  "family": "camel-edge",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::account:role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "camel-edge",
      "image": "your-account.dkr.ecr.region.amazonaws.com/camel-edge:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "CAMEL_EDGE_LOG_LEVEL",
          "value": "INFO"
        }
      ],
      "secrets": [
        {
          "name": "OPENAI_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:camel-edge/openai-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/camel-edge",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "python -c 'from camle_edge import Agent; print(\"OK\")'"],
        "interval": 30,
        "timeout": 5,
        "retries": 3
      }
    }
  ]
}
```

#### 5.1.2 Lambda 部署（无服务器）

```python
# lambda_handler.py
import json
import os
from camle_edge import Workflow
from camle_edge.backends.openai_compat import OpenAICompatBackend

def lambda_handler(event, context):
    try:
        # 解析输入
        body = json.loads(event['body'])
        workflow_config = body.get('workflow')
        input_data = body.get('input', {})

        # 创建后端
        backend = OpenAICompatBackend()

        # 执行工作流
        workflow = Workflow.from_dict(workflow_config, backend=backend)
        result = workflow.run(params=input_data)

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'run_id': result.run_id,
                'outputs': result.outputs,
                'artifacts': result.artifacts
            })
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }
```

### 5.2 Google Cloud Platform

#### 5.2.1 Cloud Run 部署

```dockerfile
# Dockerfile.cloudrun
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN pip install -e .[yaml]

# Cloud Run 特定配置
ENV PORT=8080
EXPOSE 8080

# 添加 Web 服务器
COPY gunicorn.conf.py .
CMD ["gunicorn", "--config", "gunicorn.conf.py", "wsgi:app"]
```

```python
# wsgi.py
from flask import Flask, request, jsonify
from camle_edge import Workflow
from camle_edge.backends.openai_compat import OpenAICompatBackend

app = Flask(__name__)

@app.route('/run', methods=['POST'])
def run_workflow():
    data = request.get_json()

    # 创建工作流
    backend = OpenAICompatBackend()
    workflow = Workflow.from_dict(data['workflow'], backend=backend)

    # 执行
    result = workflow.run(params=data.get('params', {}))

    return jsonify({
        'run_id': result.run_id,
        'outputs': result.outputs,
        'artifacts': result.artifacts
    })

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

### 5.3 Azure 部署

#### 5.3.1 Container Instances

```yaml
# azure-deployment.yaml
apiVersion: 2019-12-01
location: eastus
name: camel-edge-group
properties:
  containers:
  - name: camel-edge
    properties:
      image: camel-edge:latest
      resources:
        requests:
          cpu: 1.0
          memoryInGb: 2.0
      ports:
      - port: 8000
      environmentVariables:
      - name: CAMEL_EDGE_LOG_LEVEL
        value: INFO
      - name: OPENAI_API_KEY
        secureValue: ${OPENAI_API_KEY}
  osType: Linux
  ipAddress:
    type: Public
    ports:
    - port: 8000
      protocol: TCP
tags: null
type: Microsoft.ContainerInstance/containerGroups
```

## 6. 监控与日志

### 6.1 日志配置

```python
# logging_config.py
import logging
import logging.config
from pathlib import Path

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
        'json': {
            'format': '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
        }
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'standard'
        },
        'file': {
            'level': 'DEBUG',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/app/logs/camel-edge.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'json'
        },
        'syslog': {
            'level': 'INFO',
            'class': 'logging.handlers.SysLogHandler',
            'address': '/dev/log',
            'formatter': 'standard'
        }
    },
    'loggers': {
        'camle_edge': {
            'handlers': ['console', 'file', 'syslog'],
            'level': 'DEBUG',
            'propagate': False
        }
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO'
    }
}

def setup_logging():
    logging.config.dictConfig(LOGGING_CONFIG)

    # 确保日志目录存在
    Path('/app/logs').mkdir(exist_ok=True)
```

### 6.2 Prometheus 监控

```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time
import functools

# 定义指标
REQUEST_COUNT = Counter('camel_edge_requests_total', 'Total requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('camel_edge_request_duration_seconds', 'Request duration')
ACTIVE_WORKFLOWS = Gauge('camel_edge_active_workflows', 'Number of active workflows')
API_REQUESTS = Counter('camel_edge_api_requests_total', 'API requests', ['backend', 'status'])

def monitor_performance(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            REQUEST_COUNT.labels(method='unknown', endpoint=func.__name__).inc()
            return result
        finally:
            REQUEST_DURATION.observe(time.time() - start_time)
    return wrapper

def start_metrics_server(port=8001):
    start_http_server(port)
```

### 6.3 Grafana 仪表板

```json
{
  "dashboard": {
    "title": "Camel-Edge Monitoring",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(camel_edge_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(camel_edge_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Active Workflows",
        "type": "singlestat",
        "targets": [
          {
            "expr": "camel_edge_active_workflows"
          }
        ]
      }
    ]
  }
}
```

### 6.4 ELK Stack 集成

```yaml
# filebeat.yml
filebeat.inputs:
- type: log
  enabled: true
  paths:
    - /app/logs/*.log
  json.keys_under_root: true
  json.add_error_key: true

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  index: "camel-edge-%{+yyyy.MM.dd}"

setup.kibana:
  host: "kibana:5601"
```

## 7. 安全配置

### 7.1 API 密钥管理

```python
# security.py
import os
import json
import time
from cryptography.fernet import Fernet
from typing import Dict, Optional

class APIKeyManager:
    def __init__(self, key_file: str = "/app/config/encryption.key"):
        self.key_file = key_file
        self.fernet = self._load_or_create_key()

    def _load_or_create_key(self) -> Fernet:
        if os.path.exists(self.key_file):
            with open(self.key_file, 'rb') as f:
                key = f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            os.chmod(self.key_file, 0o600)  # 仅所有者可读写

        return Fernet(key)

    def encrypt_api_key(self, api_key: str) -> str:
        return self.fernet.encrypt(api_key.encode()).decode()

    def decrypt_api_key(self, encrypted_key: str) -> str:
        return self.fernet.decrypt(encrypted_key.encode()).decode()

    def rotate_keys(self, keys: Dict[str, str]) -> Dict[str, str]:
        """轮换 API 密钥"""
        new_keys = {}
        for service, encrypted_key in keys.items():
            # 解密现有密钥
            current_key = self.decrypt_api_key(encrypted_key)

            # 这里应该调用相应服务的 API 生成新密钥
            # new_key = generate_new_key(service)
            new_key = current_key  # 示例中保持不变

            # 加密新密钥
            new_keys[service] = self.encrypt_api_key(new_key)

        return new_keys
```

### 7.2 访问控制

```python
# auth.py
import jwt
import hashlib
from functools import wraps
from flask import request, jsonify

class AuthManager:
    def __init__(self, secret_key: str):
        self.secret_key = secret_key

    def generate_token(self, user_id: str, permissions: list) -> str:
        payload = {
            'user_id': user_id,
            'permissions': permissions,
            'exp': time.time() + 3600  # 1小时过期
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')

    def verify_token(self, token: str) -> dict:
        try:
            return jwt.decode(token, self.secret_key, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")

def require_permission(permission: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            token = request.headers.get('Authorization')
            if not token:
                return jsonify({'error': 'Missing token'}), 401

            try:
                payload = auth_manager.verify_token(token)
                if permission not in payload.get('permissions', []):
                    return jsonify({'error': 'Insufficient permissions'}), 403
            except ValueError as e:
                return jsonify({'error': str(e)}), 401

            return func(*args, **kwargs)
        return wrapper
    return decorator
```

### 7.3 网络安全

```yaml
# nginx.conf
server {
    listen 443 ssl http2;
    server_name camel-edge.example.com;

    # SSL 配置
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;

    # 安全头
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload";

    # 速率限制
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

    location / {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://camel-edge:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 8. 性能优化

### 8.1 缓存策略

```python
# cache.py
import redis
import pickle
import hashlib
from typing import Any, Optional
from functools import wraps

class CacheManager:
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_client = redis.from_url(redis_url)

    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """生成缓存键"""
        key_data = f"{func_name}:{args}:{kwargs}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def cached(self, ttl: int = 3600):
        """缓存装饰器"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                cache_key = self._generate_key(func.__name__, args, kwargs)

                # 尝试从缓存获取
                cached_result = self.redis_client.get(cache_key)
                if cached_result:
                    return pickle.loads(cached_result)

                # 执行函数并缓存结果
                result = func(*args, **kwargs)
                self.redis_client.setex(
                    cache_key,
                    ttl,
                    pickle.dumps(result)
                )
                return result
            return wrapper
        return decorator

# 使用示例
cache_manager = CacheManager()

@cache_manager.cached(ttl=1800)
def expensive_operation(param1: str, param2: int) -> dict:
    # 耗时操作
    return {"result": "computed_value"}
```

### 8.2 连接池配置

```python
# connection_pool.py
import aiohttp
import asyncio
from typing import Optional

class ConnectionPoolManager:
    def __init__(self, max_connections: int = 100):
        self.connector = aiohttp.TCPConnector(
            limit=max_connections,
            limit_per_host=max_connections // 4,
            ttl_dns_cache=300,
            use_dns_cache=True,
            keepalive_timeout=60,
            enable_cleanup_closed=True
        )
        self.session: Optional[aiohttp.ClientSession] = None

    async def get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                connector=self.connector,
                timeout=aiohttp.ClientTimeout(total=30)
            )
        return self.session

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
        await self.connector.close()

# 全局连接池管理器
pool_manager = ConnectionPoolManager(max_connections=100)
```

### 8.3 批处理优化

```python
# batch_processor.py
import asyncio
from typing import List, Callable, Any
from dataclasses import dataclass

@dataclass
class BatchConfig:
    batch_size: int = 10
    max_wait_time: float = 2.0
    max_concurrent_batches: int = 5

class BatchProcessor:
    def __init__(self, config: BatchConfig):
        self.config = config
        self.pending_items = []
        self.semaphore = asyncio.Semaphore(config.max_concurrent_batches)

    async def add_item(self, item: Any, process_func: Callable) -> Any:
        """添加项目到批处理队列"""
        future = asyncio.Future()
        self.pending_items.append((item, process_func, future))

        # 检查是否需要立即处理
        if len(self.pending_items) >= self.config.batch_size:
            await self._process_batch()

        return await future

    async def _process_batch(self):
        """处理当前批次"""
        if not self.pending_items:
            return

        batch = self.pending_items[:self.config.batch_size]
        self.pending_items = self.pending_items[self.config.batch_size:]

        async with self.semaphore:
            await self._execute_batch(batch)

    async def _execute_batch(self, batch: List[tuple]):
        """执行批处理"""
        tasks = []
        for item, process_func, future in batch:
            task = asyncio.create_task(
                self._process_single_item(item, process_func, future)
            )
            tasks.append(task)

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _process_single_item(self, item: Any, process_func: Callable, future: asyncio.Future):
        """处理单个项目"""
        try:
            result = await process_func(item)
            future.set_result(result)
        except Exception as e:
            future.set_exception(e)

# 使用示例
async def process_text_batch(texts: List[str]) -> List[str]:
    config = BatchConfig(batch_size=5, max_wait_time=1.0)
    processor = BatchProcessor(config)

    async def mock_process(text: str) -> str:
        await asyncio.sleep(0.1)  # 模拟处理时间
        return f"processed_{text}"

    tasks = [processor.add_item(text, mock_process) for text in texts]

    # 处理剩余项目
    if processor.pending_items:
        await processor._process_batch()

    return await asyncio.gather(*tasks)
```

## 9. 备份与恢复

### 9.1 数据备份策略

```bash
#!/bin/bash
# backup.sh

set -e

# 配置
BACKUP_DIR="/backup/camel-edge"
CAMEL_EDGE_DIR="/opt/camel-edge"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

# 创建备份目录
mkdir -p "$BACKUP_DIR/$DATE"

# 备份配置文件
echo "备份配置文件..."
tar -czf "$BACKUP_DIR/$DATE/config.tar.gz" -C "$CAMEL_EDGE_DIR" config/

# 备份工作流定义
echo "备份工作流定义..."
tar -czf "$BACKUP_DIR/$DATE/workflows.tar.gz" -C "$CAMEL_EDGE_DIR" workflows/

# 备份运行结果（可选）
if [ "$1" = "--include-runs" ]; then
    echo "备份运行结果..."
    tar -czf "$BACKUP_DIR/$DATE/runs.tar.gz" -C "$CAMEL_EDGE_DIR" runs/
fi

# 备份数据库（如果使用）
echo "备份数据库..."
docker exec camel-edge-db pg_dump -U camel_edge camel_edge > "$BACKUP_DIR/$DATE/database.sql"

# 清理旧备份
echo "清理旧备份..."
find "$BACKUP_DIR" -type d -mtime +$RETENTION_DAYS -exec rm -rf {} +

echo "备份完成: $BACKUP_DIR/$DATE"
```

### 9.2 自动化备份

```yaml
# kubernetes/cronjob-backup.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: camel-edge-backup
  namespace: camel-edge
spec:
  schedule: "0 2 * * *"  # 每天凌晨2点
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: camel-edge:latest
            command:
            - /bin/bash
            - -c
            - |
              # 执行备份脚本
              /app/scripts/backup.sh --include-runs

              # 上传到云存储
              aws s3 sync /backup s3://camel-edge-backups/$(date +%Y%m%d)/
            env:
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: access-key-id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: secret-access-key
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: camel-edge-backup-pvc
          restartPolicy: OnFailure
```

### 9.3 恢复流程

```bash
#!/bin/bash
# restore.sh

set -e

BACKUP_DATE=$1
BACKUP_DIR="/backup/camel-edge"
CAMEL_EDGE_DIR="/opt/camel-edge"

if [ -z "$BACKUP_DATE" ]; then
    echo "用法: $0 <备份日期> (格式: YYYYMMDD_HHMMSS)"
    exit 1
fi

BACKUP_PATH="$BACKUP_DIR/$BACKUP_DATE"

if [ ! -d "$BACKUP_PATH" ]; then
    echo "备份目录不存在: $BACKUP_PATH"
    exit 1
fi

# 停止服务
echo "停止 Camel-Edge 服务..."
sudo systemctl stop camel-edge

# 备份当前配置
echo "备份当前配置..."
sudo mv "$CAMEL_EDGE_DIR/config" "$CAMEL_EDGE_DIR/config.backup.$(date +%Y%m%d_%H%M%S)"

# 恢复配置文件
echo "恢复配置文件..."
sudo tar -xzf "$BACKUP_PATH/config.tar.gz" -C "$CAMEL_EDGE_DIR"

# 恢复工作流定义
echo "恢复工作流定义..."
sudo tar -xzf "$BACKUP_PATH/workflows.tar.gz" -C "$CAMEL_EDGE_DIR"

# 恢复数据库（如果需要）
if [ -f "$BACKUP_PATH/database.sql" ]; then
    echo "恢复数据库..."
    docker exec -i camel-edge-db psql -U camel_edge -d camel_edge < "$BACKUP_PATH/database.sql"
fi

# 恢复运行结果（可选）
if [ -f "$BACKUP_PATH/runs.tar.gz" ] && [ "$2" = "--include-runs" ]; then
    echo "恢复运行结果..."
    sudo tar -xzf "$BACKUP_PATH/runs.tar.gz" -C "$CAMEL_EDGE_DIR"
fi

# 修复权限
sudo chown -R camel-edge:camel-edge "$CAMEL_EDGE_DIR"

# 启动服务
echo "启动 Camel-Edge 服务..."
sudo systemctl start camel-edge

echo "恢复完成"
```

## 10. 故障处理

### 10.1 常见故障诊断

```bash
#!/bin/bash
# diagnose.sh

echo "=== Camel-Edge 故障诊断 ==="

# 检查服务状态
echo "1. 检查服务状态:"
systemctl is-active camel-edge || echo "服务未运行"
systemctl is-enabled camel-edge || echo "服务未启用"

# 检查端口占用
echo "2. 检查端口占用:"
netstat -tlnp | grep :8000 || echo "端口 8000 未被占用"

# 检查日志错误
echo "3. 最近的错误日志:"
journalctl -u camel-edge --since "1 hour ago" --priority=err --no-pager

# 检查磁盘空间
echo "4. 磁盘使用情况:"
df -h /opt/camel-edge

# 检查内存使用
echo "5. 内存使用情况:"
free -h

# 检查网络连接
echo "6. 网络连接测试:"
curl -I http://localhost:8000/health || echo "健康检查失败"

# 检查依赖服务
echo "7. 依赖服务状态:"
docker ps | grep -E "(redis|postgres)" || echo "依赖容器未运行"

# 检查环境变量
echo "8. 关键环境变量:"
env | grep -E "(OPENAI_API_KEY|CAMEL_EDGE)" | sed 's/=.*/=***/'

echo "=== 诊断完成 ==="
```

### 10.2 自动恢复脚本

```python
# auto_recovery.py
import os
import time
import subprocess
import logging
from typing import Dict, Callable

class AutoRecovery:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.recovery_actions: Dict[str, Callable] = {
            'service_down': self._restart_service,
            'port_unavailable': self._kill_port_process,
            'disk_full': self._cleanup_disk,
            'memory_high': self._restart_service,
            'api_failure': self._rotate_api_keys
        }

    def check_system_health(self) -> Dict[str, bool]:
        """检查系统健康状态"""
        health_status = {}

        # 检查服务状态
        try:
            result = subprocess.run(
                ['systemctl', 'is-active', 'camel-edge'],
                capture_output=True, text=True
            )
            health_status['service_running'] = result.stdout.strip() == 'active'
        except Exception:
            health_status['service_running'] = False

        # 检查端口可用性
        health_status['port_available'] = self._check_port(8000)

        # 检查磁盘空间
        health_status['disk_ok'] = self._check_disk_space()

        # 检查内存使用
        health_status['memory_ok'] = self._check_memory_usage()

        # 检查 API 连接
        health_status['api_ok'] = self._check_api_connection()

        return health_status

    def recover_if_needed(self):
        """如果需要则执行恢复"""
        health_status = self.check_system_health()

        for issue, is_healthy in health_status.items():
            if not is_healthy:
                self.logger.warning(f"检测到问题: {issue}")
                if issue in self.recovery_actions:
                    try:
                        self.recovery_actions[issue]()
                        self.logger.info(f"已执行恢复操作: {issue}")
                    except Exception as e:
                        self.logger.error(f"恢复操作失败 {issue}: {e}")

    def _restart_service(self):
        """重启服务"""
        subprocess.run(['systemctl', 'restart', 'camel-edge'], check=True)
        time.sleep(10)  # 等待服务启动

    def _kill_port_process(self, port: int):
        """杀死占用端口的进程"""
        try:
            result = subprocess.run(
                ['lsof', '-ti', f':{port}'],
                capture_output=True, text=True
            )
            if result.stdout.strip():
                pid = result.stdout.strip()
                subprocess.run(['kill', '-9', pid], check=True)
                self.logger.info(f"已杀死占用端口 {port} 的进程 {pid}")
        except subprocess.CalledProcessError:
            pass

    def _cleanup_disk(self):
        """清理磁盘空间"""
        # 清理旧日志
        subprocess.run(['find', '/opt/camel-edge/logs', '-name', '*.log', '-mtime', '+7', '-delete'])

        # 清理旧运行结果
        subprocess.run(['find', '/opt/camel-edge/runs', '-type', 'd', '-mtime', '+30', '-exec', 'rm', '-rf', '{}', '+'])

    def _rotate_api_keys(self):
        """轮换 API 密钥"""
        # 这里应该实现密钥轮换逻辑
        self.logger.info("API 密钥轮换功能待实现")

    def _check_port(self, port: int) -> bool:
        """检查端口是否可用"""
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result == 0
        except Exception:
            return False

    def _check_disk_space(self) -> bool:
        """检查磁盘空间"""
        try:
            result = subprocess.run(
                ['df', '/opt/camel-edge'],
                capture_output=True, text=True
            )
            lines = result.stdout.split('\n')
            if len(lines) >= 2:
                usage = lines[1].split()[4].rstrip('%')
                return int(usage) < 90
        except Exception:
            pass
        return False

    def _check_memory_usage(self) -> bool:
        """检查内存使用"""
        try:
            result = subprocess.run(['free'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            for line in lines:
                if line.startswith('Mem:'):
                    parts = line.split()
                    total = int(parts[1])
                    used = int(parts[2])
                    usage_percent = (used / total) * 100
                    return usage_percent < 90
        except Exception:
            pass
        return False

    def _check_api_connection(self) -> bool:
        """检查 API 连接"""
        try:
            import requests
            response = requests.get('http://localhost:8000/health', timeout=5)
            return response.status_code == 200
        except Exception:
            return False

# 主恢复循环
def main():
    logging.basicConfig(level=logging.INFO)
    recovery = AutoRecovery()

    while True:
        try:
            recovery.recover_if_needed()
            time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            break
        except Exception as e:
            logging.error(f"恢复循环出错: {e}")
            time.sleep(300)  # 出错后等待5分钟再继续

if __name__ == "__main__":
    main()
```

### 10.3 故障通知

```python
# notifications.py
import smtplib
import requests
from email.mime.text import MIMEText
from typing import Dict, List

class NotificationManager:
    def __init__(self, config: Dict):
        self.config = config
        self.email_config = config.get('email', {})
        self.slack_config = config.get('slack', {})
        self.webhook_config = config.get('webhook', {})

    def send_alert(self, message: str, severity: str = 'warning'):
        """发送告警通知"""
        if severity == 'critical':
            self._send_email(message, severity)
            self._send_slack(message, severity)
            self._send_webhook(message, severity)
        elif severity == 'warning':
            self._send_slack(message, severity)

    def _send_email(self, message: str, severity: str):
        """发送邮件通知"""
        if not self.email_config:
            return

        try:
            msg = MIMEText(message)
            msg['Subject'] = f'Camel-Edge Alert [{severity.upper()}]'
            msg['From'] = self.email_config['from']
            msg['To'] = ', '.join(self.email_config['to'])

            with smtplib.SMTP(
                self.email_config['smtp_host'],
                self.email_config['smtp_port']
            ) as server:
                if self.email_config.get('use_tls'):
                    server.starttls()
                if self.email_config.get('username'):
                    server.login(
                        self.email_config['username'],
                        self.email_config['password']
                    )
                server.send_message(msg)

        except Exception as e:
            print(f"发送邮件失败: {e}")

    def _send_slack(self, message: str, severity: str):
        """发送 Slack 通知"""
        if not self.slack_config:
            return

        try:
            webhook_url = self.slack_config['webhook_url']
            payload = {
                'text': f'*Camel-Edge Alert [{severity.upper()}]*\n{message}',
                'username': 'Camel-Edge Bot',
                'icon_emoji': ':warning:' if severity == 'warning' else ':rotating_light:'
            }

            response = requests.post(webhook_url, json=payload)
            response.raise_for_status()

        except Exception as e:
            print(f"发送 Slack 通知失败: {e}")

    def _send_webhook(self, message: str, severity: str):
        """发送 Webhook 通知"""
        if not self.webhook_config:
            return

        try:
            url = self.webhook_config['url']
            payload = {
                'service': 'camel-edge',
                'severity': severity,
                'message': message,
                'timestamp': time.time()
            }

            response = requests.post(url, json=payload)
            response.raise_for_status()

        except Exception as e:
            print(f"发送 Webhook 通知失败: {e}")

# 使用示例
notification_config = {
    'email': {
        'smtp_host': 'smtp.example.com',
        'smtp_port': 587,
        'use_tls': True,
        'username': 'alerts@example.com',
        'password': 'password',
        'from': 'alerts@example.com',
        'to': ['admin@example.com']
    },
    'slack': {
        'webhook_url': 'https://hooks.slack.com/services/...'
    },
    'webhook': {
        'url': 'https://monitoring.example.com/webhook'
    }
}

notifier = NotificationManager(notification_config)
notifier.send_alert("Camel-Edge 服务重启", "warning")
```

---

本部署与运维指南提供了 Camel-Edge 在各种环境下的完整部署方案，包括本地、Docker、Kubernetes 和云平台部署，以及监控、安全、备份和故障处理的最佳实践。