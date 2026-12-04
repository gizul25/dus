# Kubernetes deployment (Minikube)

This Kubernetes deployment is intended for development and evaluation with
Minikube. It demonstrates Kubernetes Secrets, persistent volume claims, probes,
resource requests and limits, restrictive pod security contexts, NetworkPolicies,
and ingress. It is not a highly available cluster: MongoDB, Kafka, Mosquitto,
and the WebSocket service each run as a single instance. The backend currently
keeps desk tracking state in process memory, so it must run as one replica;
making that state shared and safe for concurrent updates is required before
scaling the backend.

## Prerequisites

- Docker
- Minikube
- `kubectl`
- OpenSSL
- A Bash-compatible terminal with `minikube`, `kubectl`, and `openssl` on `PATH`

The NetworkPolicies require a Container Network Interface (CNI) plugin that
enforces network policies. Start Minikube with Calico, and enable the ingress
controller and metrics server:

```bash
minikube start --cni=calico
minikube addons enable ingress
minikube addons enable metrics-server
kubectl config use-context minikube
```

If you already created a Minikube cluster with another CNI, recreate it with
Calico before applying these manifests.

## Build application images

From the repository root, build the images into Minikube's image store:

```bash
minikube image build -t dus-backend:local -f infra/k8s/Dockerfile.backend .
minikube image build -t dus-frontend:local -f infra/k8s/Dockerfile.frontend .
```

The manifests use these local image tags with `imagePullPolicy: IfNotPresent`.
Rebuild the images and restart the corresponding Deployment after changing
application code.

## Create credentials and MQTT certificates

Create the namespace before its Secrets. Generate unique values locally; the
following Bash example uses OpenSSL-generated hex strings and does not store
them in the repository:

```bash
kubectl create namespace dus --dry-run=client -o yaml | kubectl apply -f -
mongo_user=dus
mongo_password=$(openssl rand -hex 24)
jwt_secret=$(openssl rand -hex 32)
kubectl create secret generic dus-secrets --namespace dus \
  --from-literal="mongo-root-username=$mongo_user" \
  --from-literal="mongo-root-password=$mongo_password" \
  --from-literal="jwt-secret=$jwt_secret"
```

Mosquitto requires a CA and a server certificate, supplied as the `mqtt-tls`
Secret. Create a local CA and a server certificate with DNS names matching the
in-cluster service:

```bash
openssl genrsa -out ca.key 3072
openssl req -x509 -new -key ca.key -sha256 -days 3650 \
  -subj "/CN=dus-mqtt-ca" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" -out ca.crt
openssl genrsa -out tls.key 2048
openssl req -new -key tls.key -subj "/CN=mqtt.dus.svc.cluster.local" \
  -out mqtt.csr
cat > mqtt-server.ext <<'EOF'
subjectAltName=DNS:mqtt,DNS:mqtt.dus,DNS:mqtt.dus.svc,DNS:mqtt.dus.svc.cluster.local
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
EOF
openssl x509 -req -in mqtt.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out tls.crt -days 825 -sha256 -extfile mqtt-server.ext
kubectl create secret generic mqtt-tls --namespace dus \
  --from-file=ca.crt=ca.crt --from-file=tls.crt=tls.crt --from-file=tls.key=tls.key
```

The broker requires client-certificate authentication. For a test client,
generate a separate certificate signed by the same CA; its common name becomes
the MQTT username used by the configured topic ACL:

```bash
openssl genrsa -out client.key 2048
openssl req -new -key client.key -subj "/CN=pico-001" -out client.csr
cat > mqtt-client.ext <<'EOF'
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=clientAuth
EOF
openssl x509 -req -in client.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out client.crt -days 825 -sha256 -extfile mqtt-client.ext
```

Do not commit the generated private keys or certificate files. These
self-signed certificates and credentials are only for this local Minikube
evaluation; do not reuse them in another environment.

## Deploy

Apply the Kustomize package:

```bash
kubectl apply -k infra/k8s
kubectl -n dus get pods,pvc,services,ingress
kubectl -n dus rollout status statefulset/mongodb
kubectl -n dus rollout status statefulset/kafka
kubectl -n dus rollout status statefulset/mqtt
kubectl -n dus rollout status deployment/backend
kubectl -n dus rollout status deployment/websocket
kubectl -n dus rollout status deployment/frontend
```

The backend waits for MongoDB and the WebSocket service creates its Kafka topics
before starting. If a workload does not become ready, inspect it with
`kubectl -n dus describe pod <pod-name>` and `kubectl -n dus logs <pod-name>`.
MongoDB, Kafka, and Mosquitto each use a persistent volume claim. Do not delete
those claims unless you intend to delete the stored data.

Map `dus.local` to the Minikube IP in the host machine's hosts file, for
example:

```text
<minikube-ip> dus.local
```

Get the address with `minikube ip`. The Ingress is HTTP-only by default and is
for local use. For HTTPS, configure an Ingress TLS Secret and update the
frontend Deployment's `ORIGIN` to the external `https://` origin; the current
`ORIGIN` value is `http://dus.local`.

## Manual smoke tests

1. Open `http://dus.local/` and confirm the frontend loads.
2. Open `http://dus.local/api/docs` and confirm the backend OpenAPI page loads.
   The backend readiness endpoint is `http://dus.local/api/healthz/ready`.
3. Use the tracking API in OpenAPI to create or update desk state. Restart the
   backend with `kubectl -n dus rollout restart deployment/backend`, wait for
   rollout completion, and verify the state remains available. The snapshots
   and measurement history are stored in MongoDB.
4. Open the WebSocket test page in the frontend and send a message between two
   browser sessions. WebSocket connections are not shared across replicas, so
   keep the WebSocket Deployment at one replica.
5. To verify the MQTT TLS listener, port-forward the service in one terminal:

   ```bash
   kubectl -n dus port-forward service/mqtt 8883:8883
   ```

   In another terminal, with a Mosquitto client installed, publish using the
   generated CA and client certificate:

   ```bash
   mosquitto_pub -h localhost -p 8883 --cafile ca.crt \
     --cert client.crt --key client.key \
     -t pico/pico-001/test -m smoke-test
   ```

   The project does not yet include a backend MQTT ingestion subscriber, so
   this verifies broker TLS and authorization only, not Pico-to-database
   ingestion.
6. Confirm the frontend Horizontal Pod Autoscaler (HPA) reports metrics with
   `kubectl -n dus get hpa frontend`. Metrics may take a few minutes to appear.

The frontend is autoscaled from one to three replicas when metrics are
available. Backend scaling is intentionally disabled until its desk state is
shared and updates are coordinated between replicas. The WebSocket service also
remains at one replica because active connections are process-local. Kafka is
a single combined KRaft broker/controller with cluster-internal plaintext
traffic, suitable only for this local cluster.

## Remove the deployment

Remove the deployment:

```bash
kubectl delete -k infra/k8s
```

This deletes the namespace and its PVCs, which may delete the MongoDB, Kafka,
and MQTT data depending on the storage provisioner's reclaim policy. Back up
data first if it must be retained.
