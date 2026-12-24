# demo.py - live demo for the presentation (not part of the submission)
# Run from the project2 folder:  python demo.py
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from messenger import MessengerClient
from lib import (
    generate_ecdsa, generate_eg, sign_with_ecdsa, compute_dh,
    hmac_to_aes_key, decrypt_with_gcm, gov_encryption_data_str,
)


def short(b: bytes) -> str:
    return "..." + b.hex()[-10:]


def gov_decrypt(secret, message):
    header, ciphertext = message
    gov_key = hmac_to_aes_key(compute_dh(secret, header["v_gov"]), gov_encryption_data_str)
    mk = decrypt_with_gcm(gov_key, header["c_gov"], header["iv_gov"], decode_bytes=False)
    return decrypt_with_gcm(mk, ciphertext, header["receiver_iv"], str(header))


def line(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


# ---------------------------------------------------------------- setup
ca = generate_ecdsa()
gov = generate_eg()
alice = MessengerClient(ca["public"], gov["public"])
bob = MessengerClient(ca["public"], gov["public"])

alice_cert = alice.generate_certificate("alice")
bob_cert = bob.generate_certificate("bob")
alice.receive_certificate(bob_cert, sign_with_ecdsa(ca["private"], str(bob_cert)))
bob.receive_certificate(alice_cert, sign_with_ecdsa(ca["private"], str(alice_cert)))

clients = {"alice": alice, "bob": bob}
other = {"alice": "bob", "bob": "alice"}

# ------------------------------------------------- 1. conversation (Q3)
line("1. Conversation from question 3")
conversation = [
    ("alice", "Hi Bob, what is the code of our locker?"),
    ("alice", "I need my laptop."),
    ("bob", "The code is 4071."),
    ("alice", "It works, thanks! I deleted your message."),
    ("bob", "Good, see you in class."),
]

recorded = []          # what an eavesdropper (Mallory) records
last_pub = {}
for i, (sender, text) in enumerate(conversation, 1):
    receiver = other[sender]
    msg = clients[sender].send_message(receiver, text)
    header, _ = msg
    recorded.append(msg)
    new_key = last_pub.get(sender) != header["dh_pub"]
    last_pub[sender] = header["dh_pub"]
    got = clients[receiver].receive_message(sender, msg)
    note = "NEW DH key -> new sending chain" if new_key else "same DH key -> same chain"
    print(f"[{i}] {sender:>5} -> {receiver:<5} dh_pub={short(header['dh_pub'])} "
          f"n={header['n']}  ({note})")
    print(f"      decrypted: {got!r}")

# --------------------------------------------------- 2. tampering
line("2. Tampering: flip one byte of a new ciphertext")
header, (ct, tag) = alice.send_message("bob", "Secret: meet at 7pm")
bad = bytearray(ct)
bad[0] ^= 0x01
try:
    bob.receive_message("alice", (header, (bytes(bad), tag)))
    print("Bob accepted the tampered message (this should not happen!)")
except Exception as e:
    print(f"Bob rejected it: {type(e).__name__}: {e}")
print("Original message still works:", repr(bob.receive_message("alice", (header, (ct, tag)))))

# --------------------------------------------------- 3. replay
line("3. Replay: Mallory sends message 1 to Bob again")
try:
    bob.receive_message("alice", recorded[0])
    print("Bob accepted the replay (this should not happen!)")
except Exception as e:
    print(f"Bob rejected it: {type(e).__name__}")

# ------------------------------------------- 4. government access
line("4. Government access: decrypt the recorded messages with the gov key")
for i, msg in enumerate(recorded, 1):
    print(f"[{i}] gov reads: {gov_decrypt(gov['private'], msg)!r}")
