# Network Configuration for 192.168.178.0/24 Subnet Access

This guide explains how to configure the AI Network Agent to be accessible from the **192.168.178.0/24** subnet.

## Current Status

The application is deployed and running in Kubernetes:
- **Current Access**: http://192.168.49.2:30501 (via NodePort)
- **Target**: Make accessible on 192.168.178.0/24 subnet with a specific IP

## Configuration Options

### Option 1: Using LoadBalancer Service (Recommended if available)

If your Kubernetes cluster has a LoadBalancer provider (MetalLB, cloud provider, etc.):

```bash
# Apply the LoadBalancer service
kubectl apply -f k8s/service-loadbalancer.yaml

# Check the service
kubectl get svc ai-network-agent-external

# Wait for EXTERNAL-IP to be assigned
kubectl get svc ai-network-agent-external -w
```

**Access URL**: http://192.168.178.100 (or the IP you configured)

**To customize the IP address:**
1. Edit `k8s/service-loadbalancer.yaml`
2. Change `loadBalancerIP: 192.168.178.100` to your desired IP
3. Apply the changes: `kubectl apply -f k8s/service-loadbalancer.yaml`

### Option 2: Using External IPs

If LoadBalancer is not available, use the externalIPs method:

```bash
# Delete the existing service (optional)
kubectl delete svc ai-network-agent

# Apply the service with external IP
kubectl apply -f k8s/service-loadbalancer.yaml

# Verify
kubectl get svc ai-network-agent-external-ip
```

**Access URL**: http://192.168.178.100:5001 (or the IP you configured)

**Requirements**:
- The Kubernetes node must have an interface on the 192.168.178.0/24 network
- The specified IP must not be in use by another service

### Option 3: MetalLB Setup (for Bare Metal Clusters)

If you're running a bare metal Kubernetes cluster without a LoadBalancer provider, install MetalLB:

#### Step 1: Install MetalLB

```bash
# Install MetalLB
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.14.9/config/manifests/metallb-native.yaml

# Wait for MetalLB to be ready
kubectl wait --namespace metallb-system \
  --for=condition=ready pod \
  --selector=app=metallb \
  --timeout=90s
```

#### Step 2: Configure IP Address Pool

Create a file `metallb-config.yaml`:

```yaml
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: network-pool
  namespace: metallb-system
spec:
  addresses:
  - 192.168.178.100-192.168.178.110  # Your IP range
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
  name: network-advertisement
  namespace: metallb-system
spec:
  ipAddressPools:
  - network-pool
```

Apply the configuration:

```bash
kubectl apply -f metallb-config.yaml
```

#### Step 3: Apply LoadBalancer Service

```bash
kubectl apply -f k8s/service-loadbalancer.yaml

# Check assigned IP
kubectl get svc ai-network-agent-external
```

### Option 4: Host Network Mode

Use the host's network directly (simplest but less isolated):

Edit the deployment to use hostNetwork:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-network-agent
spec:
  template:
    spec:
      hostNetwork: true
      containers:
      - name: ai-network-agent
        ports:
        - containerPort: 5001
          hostPort: 5001
```

**Access**: http://<node-ip-on-178-subnet>:5001

## Verification Steps

### 1. Check Service Status

```bash
# List all services
kubectl get svc

# Detailed service info
kubectl describe svc ai-network-agent-external
```

### 2. Check Pod Connectivity

```bash
# Get pod name
kubectl get pods

# Test from inside the pod
kubectl exec -it <pod-name> -- curl http://localhost:5001/_stcore/health
```

### 3. Test from External Network

From a machine on the 192.168.178.0/24 network:

```bash
# Test connectivity
ping 192.168.178.100

# Test HTTP access
curl http://192.168.178.100/_stcore/health

# Or open in browser
# http://192.168.178.100
```

## Troubleshooting

### Issue: LoadBalancer stuck in "Pending"

**Cause**: No LoadBalancer provider available in the cluster

**Solutions**:
1. Install MetalLB (see Option 3)
2. Use externalIPs instead (see Option 2)
3. Use NodePort and access via node IP

### Issue: Cannot reach the external IP

**Cause**: Network routing issue

**Checks**:
```bash
# Check if the node has an interface on 192.168.178.0/24
ip addr show

# Check routes
ip route

# Verify firewall rules
sudo iptables -L -n -v
```

**Solutions**:
1. Ensure the Kubernetes node has an interface on 192.168.178.0/24
2. Add a route if needed:
   ```bash
   sudo ip route add 192.168.178.0/24 via <gateway-ip>
   ```
3. Check firewall rules:
   ```bash
   # Allow traffic on port 5001
   sudo ufw allow 5001/tcp
   # Or for the entire subnet
   sudo ufw allow from 192.168.178.0/24
   ```

### Issue: Service created but not accessible

**Checks**:
```bash
# Check service endpoints
kubectl get endpoints ai-network-agent-external

# Check pod logs
kubectl logs -f deployment/ai-network-agent

# Check node ports
kubectl get svc ai-network-agent -o wide
```

## Network Diagram

```
┌─────────────────────────────────────────────┐
│  192.168.178.0/24 Network                   │
│                                             │
│  ┌──────────────────────────────┐          │
│  │  Client (192.168.178.x)      │          │
│  └──────────────┬───────────────┘          │
│                 │                           │
│                 ▼                           │
│  ┌──────────────────────────────┐          │
│  │  LoadBalancer IP             │          │
│  │  (192.168.178.100)           │          │
│  └──────────────┬───────────────┘          │
└─────────────────┼───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│  Kubernetes Cluster                         │
│                                             │
│  ┌──────────────────────────────┐          │
│  │  Service: ai-network-agent   │          │
│  │  (ClusterIP: 10.x.x.x)       │          │
│  └──────────────┬───────────────┘          │
│                 │                           │
│                 ▼                           │
│  ┌──────────────────────────────┐          │
│  │  Pod: ai-network-agent       │          │
│  │  (PodIP: 10.x.x.x:5001)      │          │
│  └──────────────────────────────┘          │
└─────────────────────────────────────────────┘
```

## Quick Start Commands

### Using LoadBalancer (with MetalLB):

```bash
# 1. Install MetalLB
kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.14.9/config/manifests/metallb-native.yaml

# 2. Configure IP pool (edit IP range as needed)
cat <<EOF | kubectl apply -f -
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: network-pool
  namespace: metallb-system
spec:
  addresses:
  - 192.168.178.100-192.168.178.110
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
  name: network-advertisement
  namespace: metallb-system
spec:
  ipAddressPools:
  - network-pool
EOF

# 3. Apply LoadBalancer service
kubectl apply -f k8s/service-loadbalancer.yaml

# 4. Check the external IP
kubectl get svc ai-network-agent-external

# 5. Access the application
echo "Access at: http://$(kubectl get svc ai-network-agent-external -o jsonpath='{.status.loadBalancer.ingress[0].ip}')"
```

### Using externalIPs (simpler, no additional setup):

```bash
# 1. Apply service with external IP
kubectl apply -f k8s/service-loadbalancer.yaml

# 2. Access the application
echo "Access at: http://192.168.178.100:5001"
```

## Security Considerations

1. **Firewall Rules**: Ensure proper firewall rules are in place
2. **Network Policies**: Consider implementing Kubernetes Network Policies
3. **TLS/SSL**: Add TLS termination for production use
4. **Authentication**: The application should have proper authentication

## Production Recommendations

1. **Use Ingress Controller** with TLS:
   ```bash
   kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/cloud/deploy.yaml
   ```

2. **Add TLS Certificate**:
   ```bash
   kubectl create secret tls ai-network-agent-tls \
     --cert=path/to/cert.pem \
     --key=path/to/key.pem
   ```

3. **Create Ingress Resource**:
   ```yaml
   apiVersion: networking.k8s.io/v1
   kind: Ingress
   metadata:
     name: ai-network-agent-ingress
   spec:
     tls:
     - hosts:
       - ai-network-agent.yourdomain.com
       secretName: ai-network-agent-tls
     rules:
     - host: ai-network-agent.yourdomain.com
       http:
         paths:
         - path: /
           pathType: Prefix
           backend:
             service:
               name: ai-network-agent
               port:
                 number: 5001
   ```

## Support

For issues or questions:
1. Check pod logs: `kubectl logs -f deployment/ai-network-agent`
2. Check service status: `kubectl describe svc ai-network-agent-external`
3. Review the main deployment guide: `KUBERNETES_DEPLOYMENT.md`
