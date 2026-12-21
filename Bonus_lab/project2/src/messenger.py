###############################################################################
# CS 255
# 1/12/25
# 
# messenger.py
# ______________
# Please implement the functions below according to the assignment spec
###############################################################################
from lib import (
    gen_random_salt,
    generate_eg,
    compute_dh,
    verify_with_ecdsa,
    hmac_to_aes_key,
    hmac_to_hmac_key,
    hkdf,
    encrypt_with_gcm,
    decrypt_with_gcm,
    gov_encryption_data_str
)
MK_CONST = "message-key"
CK_CONST = "chain-key"
RK_INFO = "ratchet-root"

class MessengerClient:
    def __init__(self, cert_authority_public_key: bytes, gov_public_key: bytes):
        """
        The certificate authority DSA public key is used to
        verify the authenticity and integrity of certificates
        of other users (see handout and receive_certificate)
        """
        # Feel free to store data as needed in the objects below
        # and modify their structure as you see fit.
        self.ca_public_key = cert_authority_public_key
        self.gov_public_key = gov_public_key
        self.conns = {}  # data for each active connection
        # self.conns[name] = {
        #     "DHs": dict từ generate_eg() -> cặp khóa ratchet của mình
        #     "DHr": bytes -> khóa công khai ratchet mới nhất của đối phương
        #     "RK":  bytes -> root key
        #     "CKs": bytes -> chain key gửi   (None nếu chưa có)
        #     "CKr": bytes -> chain key nhận  (None nếu chưa có)
        #     "Ns":  int   -> số tin đã gửi trong chain hiện tại
        #     "Nr":  int   -> số tin đã nhận trong chain hiện tại
        # }
        self.certs = {}  # certificates of other users


    def generate_certificate(self, username: str) -> dict:
        """
        Generate a certificate to be stored with the certificate authority.
        The certificate must contain the field "username".

        Inputs:
            username: str

        Returns:
            certificate: dict
        """
        raise NotImplementedError("not implemented!")
        certificate = {}
        return certificate


    def receive_certificate(self, certificate: dict, signature: bytes) -> None:
        """
        Receive and store another user's certificate.

        Inputs:
            certificate: dict
            signature: bytes

        Returns:
            None
        """
        raise NotImplementedError("not implemented!")


    def send_message(self, name: str, plaintext: str) -> tuple[dict, tuple[bytes, bytes]]:
        """
        Generate the message to be sent to another user.

        Inputs:
            name: str
            plaintext: str

        Returns:
            (header, ciphertext): tuple(dict, tuple(bytes, bytes))
        """
        raise NotImplementedError("not implemented!")
        header = {}
        ciphertext = ""
        return header, ciphertext


    def receive_message(self, name: str, message: tuple[dict, tuple[bytes, bytes]]) -> str:
        """
        Decrypt a message received from another user.

        Inputs:
            name: str
            message: tuple(dict, tuple(bytes, bytes))

        Returns:
            plaintext: str
        """
        raise NotImplementedError("not implemented!")
        header, ciphertext = message
        plaintext = ""
        return plaintext

    def _kdf_ck(self, ck: bytes) -> tuple[bytes, bytes]:
        """ Symmetric ratchetL: quay chain key 1 nac -> (ck',mk)"""
        mk = hmac_to_aes_key(ck, MK_CONST)
        ck_new = hmac_to_hmac_key(ck, CK_CONST)
        return ck_new, mk

    def _kdf_rk(self, rk: bytes, dh_out: bytes) -> tuple[bytes, bytes]:
        """ Dh ratchet: trong root key voi bi mat DH -> (rk moi, ck moi)"""
        rk_new, ck_new = hkdf(dh_out, rk, RK_INFO)
        return rk_new, ck_new