# E08: Alice and Bob both send a first message before receiving anything
# Run from the project2 folder:  python experiments/e08_both_first.py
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

x = a.send_message("bob", "hi from alice")
y = b.send_message("alice", "hi from bob")
for who, f in [("bob gets alice's", lambda: b.receive_message("alice", x)),
               ("alice gets bob's", lambda: a.receive_message("bob", y))]:
    try:
        print(who, ":", f())
    except Exception as e:
        print(who, ": rejected,", type(e).__name__, e)
