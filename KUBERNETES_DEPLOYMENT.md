# Kubernetes Deployment Guide - AI Network Agent

This guide will help you deploy the AI Network Agent application to your Kubernetes cluster.

## Prerequisites

- Kubernetes cluster (v1.19+) installed and running
- `kubectl` configured to access your cluster
- Docker installed (for building the image)
- Sufficient resources in your cluster (at least 2Gi memory and 1 CPU core available)

## Quick Start

### 1. Verify Kubernetes Cluster

```bash
# Check cluster status
kubectl cluster-info

# Verify nodes are ready
kubectl get nodes

# Check available resources
kubectl top nodes
```

### 2. Build Docker Image

```bash
# Navigate to project directory
cd /home/fareed/Desktop/Working-Ai-Network-Agent-Dec-2025

# Build the Docker image
docker build -t ai-network-agent:latest .

# Verify the image
docker images | grep ai-network-agent
```

**For Minikube users:**
```bash
# Use Minikube's Docker daemon
eval $(minikube docker-env)

# Build the image
docker build -t ai-network-agent:latest .
```

### 3. Deploy to Kubernetes

```bash
# Create namespace (optional but recommended)
kubectl create namespace ai-network-agent

# Apply ConfigMap and Secrets
kubectl apply -f k8s/configmap.yaml -n ai-network-agent

# Apply Deployment
kubectl apply -f k8s/deployment.yaml -n ai-network-agent

# Apply Service
kubectl apply -f k8s/service.yaml -n ai-network-agent
```

**Or deploy everything at once:**
```bash
kubectl apply -f k8s/ -n ai-network-agent
```

### 4. Verify Deployment

```bash
# Check deployment status
kubectl get deployments -n ai-network-agent

# Check pods
kubectl get pods -n ai-network-agent

# Check service
kubectl get svc -n ai-network-agent

# View pod logs
kubectl logs -f deployment/ai-network-agent -n ai-network-agent
```

### 5. Access the Application

#### Option A: NodePort (Default)
```bash
# Get the node IP
kubectl get nodes -o wide

# The service is exposed on NodePort 30501
# Access: http://<node-ip>:30501
```

For Minikube:
```bash
minikube service ai-network-agent -n ai-network-agent
```

#### Option B: Port Forwarding (for testing)
```bash
kubectl port-forward -n ai-network-agent deployment/ai-network-agent 5001:5001

# Access: http://localhost:5001
```

#### Option C: LoadBalancer (if supported)
Edit `k8s/service.yaml` and uncomment the LoadBalancer section, then:
```bash
kubectl apply -f k8s/service.yaml -n ai-network-agent

# Get the external IP
kubectl get svc ai-network-agent-lb -n ai-network-agent
```

## Configuration

### Environment Variables

Edit `k8s/configmap.yaml` to customize:

```yaml
data:
  APP_ENV: "production"
  LOG_LEVEL: "INFO"
  ENABLE_SELF_HEALING: "true"
```

Apply changes:
```bash
kubectl apply -f k8s/configmap.yaml -n ai-network-agent
kubectl rollout restart deployment/ai-network-agent -n ai-network-agent
```

### Secrets Management

For sensitive data like API keys:

```bash
# Create secrets
kubectl create secret generic ai-network-agent-secrets \
  --from-literal=api-key=your-api-key-here \
  --from-literal=llm-api-key=your-llm-api-key-here \
  -n ai-network-agent

# Or use a file
kubectl create secret generic ai-network-agent-secrets \
  --from-file=api-key=./api-key.txt \
  -n ai-network-agent
```

### Persistent Storage

The deployment uses PersistentVolumeClaims for:
- Agent memory (`agent_memory`)
- Research cache (`research_cache`)

Check PVCs:
```bash
kubectl get pvc -n ai-network-agent
```

## Scaling

### Horizontal Scaling

```bash
# Scale to 3 replicas
kubectl scale deployment/ai-network-agent --replicas=3 -n ai-network-agent

# Auto-scaling
kubectl autoscale deployment/ai-network-agent \
  --cpu-percent=70 \
  --min=1 \
  --max=5 \
  -n ai-network-agent
```

### Resource Limits

Edit `k8s/deployment.yaml` to adjust:

```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "250m"
  limits:
    memory: "2Gi"
    cpu: "1000m"
```

## Monitoring

### Check Application Health

```bash
# Pod status
kubectl get pods -n ai-network-agent -w

# Pod logs
kubectl logs -f deployment/ai-network-agent -n ai-network-agent

# Describe pod for events
kubectl describe pod <pod-name> -n ai-network-agent

# Execute commands in pod
kubectl exec -it <pod-name> -n ai-network-agent -- /bin/bash
```

### Health Checks

The deployment includes:
- **Liveness Probe**: Checks if the application is running
- **Readiness Probe**: Checks if the application is ready to serve traffic

Both probes use Streamlit's health endpoint: `/_stcore/health`

## Troubleshooting

### Pod Not Starting

```bash
# Check pod events
kubectl describe pod <pod-name> -n ai-network-agent

# Check logs
kubectl logs <pod-name> -n ai-network-agent

# Common issues:
# 1. Image pull errors - verify image name and tag
# 2. Resource constraints - check node resources
# 3. Configuration errors - verify ConfigMap and Secrets
```

### Image Pull Errors

```bash
# For local images with Minikube
eval $(minikube docker-env)
docker build -t ai-network-agent:latest .

# Ensure imagePullPolicy is set to IfNotPresent or Never
```

### Storage Issues

```bash
# Check PVC status
kubectl get pvc -n ai-network-agent

# Check PV
kubectl get pv

# If PVC is pending, you may need to configure a StorageClass
kubectl get storageclass
```

### Application Not Accessible

```bash
# Check service
kubectl get svc -n ai-network-agent

# Check endpoints
kubectl get endpoints -n ai-network-agent

# Test from within cluster
kubectl run -it --rm debug --image=busybox --restart=Never -n ai-network-agent -- sh
wget -O- http://ai-network-agent:5001/_stcore/health
```

## Updating the Application

### Update Image

```bash
# Rebuild image
docker build -t ai-network-agent:v2.0 .

# Update deployment
kubectl set image deployment/ai-network-agent \
  ai-network-agent=ai-network-agent:v2.0 \
  -n ai-network-agent

# Or edit deployment
kubectl edit deployment/ai-network-agent -n ai-network-agent

# Check rollout status
kubectl rollout status deployment/ai-network-agent -n ai-network-agent
```

### Rollback

```bash
# View rollout history
kubectl rollout history deployment/ai-network-agent -n ai-network-agent

# Rollback to previous version
kubectl rollout undo deployment/ai-network-agent -n ai-network-agent

# Rollback to specific revision
kubectl rollout undo deployment/ai-network-agent --to-revision=2 -n ai-network-agent
```

## Backup and Restore

### Backup

```bash
# Export all resources
kubectl get all -n ai-network-agent -o yaml > backup.yaml

# Backup PVC data
kubectl exec <pod-name> -n ai-network-agent -- tar czf /tmp/backup.tar.gz /app/agent_memory /app/research_cache
kubectl cp <pod-name>:/tmp/backup.tar.gz ./backup.tar.gz -n ai-network-agent
```

### Restore

```bash
# Apply backup
kubectl apply -f backup.yaml

# Restore data
kubectl cp ./backup.tar.gz <pod-name>:/tmp/backup.tar.gz -n ai-network-agent
kubectl exec <pod-name> -n ai-network-agent -- tar xzf /tmp/backup.tar.gz -C /
```

## Uninstalling

```bash
# Delete all resources in namespace
kubectl delete namespace ai-network-agent

# Or delete individual resources
kubectl delete -f k8s/ -n ai-network-agent
```

## Production Considerations

### Security

1. **Use Secrets for sensitive data**
2. **Enable RBAC** - Create ServiceAccount and RoleBindings
3. **Network Policies** - Restrict traffic between pods
4. **Pod Security Policies** - Enforce security standards
5. **Use private image registry**

### High Availability

1. **Multiple replicas** - At least 3 for production
2. **Pod Disruption Budget** - Ensure minimum availability
3. **Node affinity** - Spread pods across nodes
4. **Resource quotas** - Prevent resource exhaustion

### Monitoring and Logging

1. **Prometheus** - For metrics collection
2. **Grafana** - For visualization
3. **ELK/EFK Stack** - For centralized logging
4. **Alerting** - Set up alerts for critical issues

### Example Production Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-network-agent
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 1
  template:
    spec:
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchExpressions:
                - key: app
                  operator: In
                  values:
                  - ai-network-agent
              topologyKey: kubernetes.io/hostname
```

## Support

For issues and questions:
- Check application logs: `kubectl logs -f deployment/ai-network-agent -n ai-network-agent`
- Review Kubernetes events: `kubectl get events -n ai-network-agent --sort-by='.lastTimestamp'`
- Consult the main README.md for application-specific information

## Additional Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [kubectl Cheat Sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/)
- [Streamlit Documentation](https://docs.streamlit.io/)
