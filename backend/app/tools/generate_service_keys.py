import os
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

def get_key_paths(service_name):
    KEYS_DIRECTORY = os.path.join(os.path.dirname(__file__), "../../keys")
    service_keys_directory = os.path.join(KEYS_DIRECTORY, service_name)

    private_key_path = os.path.join(service_keys_directory, "private.pem")
    public_key_path = os.path.join(service_keys_directory, "public.pem")

    return private_key_path, public_key_path

def generate_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    return private_key, public_key

def save_keys(service_name, private_key, public_key):
    private_key_path, public_key_path = get_key_paths(service_name)
    os.makedirs(os.path.dirname(private_key_path), exist_ok=True)
    if os.path.exists(private_key_path) or os.path.exists(public_key_path):
        raise FileExistsError(f"Keys for {service_name} already exist")

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    with open(private_key_path, 'wb') as f:
        f.write(private_pem)
    with open(public_key_path, 'wb') as f:
        f.write(public_pem)

def load_keys(service_name):
    private_key_path, public_key_path = get_key_paths(service_name)

    with open(private_key_path, 'rb') as f:
        private_pem = f.read()
    with open(public_key_path, 'rb') as f:
        public_pem = f.read()

    private_key = serialization.load_pem_private_key(private_pem, password=None)
    public_key = serialization.load_pem_public_key(public_pem)

    return private_key, public_key

def load_private_key(service_name):
    private_key_path, _ = get_key_paths(service_name)

    with open(private_key_path, 'rb') as f:
        private_pem = f.read()

    return serialization.load_pem_private_key(private_pem, password=None)

def load_public_key(service_name):
    _, public_key_path = get_key_paths(service_name)

    with open(public_key_path, 'rb') as f:
        public_pem = f.read()

    return serialization.load_pem_public_key(public_pem)


if __name__ == '__main__':
    service_name = input("Service name: ")
    private_key, public_key = generate_keys()
    save_keys(service_name, private_key, public_key)

    # private_key, public_key = load_keys(service_name)
    # print(private_key.key_size)
    # print(public_key.key_size)