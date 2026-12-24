# E06: Alice sends m1, m2; Bob receives m2 first (out-of-order message)
# Run from the project2 folder:  python experiments/e06_out_of_order.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from messenger import MessengerClient
from lib import generate_ecdsa, generate_eg, sign_with_ecdsa

ca, gov = generate_ecdsa(), generate_eg()
a = MessengerClient(ca["public"], gov["public"])
b = MessengerClient(ca["public"], gov["public"])
cert_a, cert_b = a.generate_certificate("alice"), b.generate_certificate("bob")
a.receive_certificate(cert_b, sign_with_ecdsa(ca["private"], str(cert_b)))
b.receive_certificate(cert_a, sign_with_ecdsa(ca["private"], str(cert_a)))

c1 = a.send_message("bob", "message 1")
c2 = a.send_message("bob", "message 2")
try:
    print("receive m2 first:", b.receive_message("alice", c2))
except Exception as e:
    print("receive m2 first: rejected,", type(e).__name__, e)
print("then m1:", b.receive_message("alice", c1))
