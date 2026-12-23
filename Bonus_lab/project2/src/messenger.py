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
# ===================== QUY ƯỚC CHUNG A - B =====================
# Phần B:
#   generate_certificate(username):
#       self.my_keys = generate_eg()
#       certificate = {"username": username, "public_key": self.my_keys["public"]}
#   receive_certificate(certificate, signature):
#       chữ ký được ký trên str(certificate)
#       hợp lệ  -> self.certs[certificate["username"]] = certificate
#       sai     -> raise ValueError("Tampering detected!")   (đúng từng chữ, test 6)
#   _gov_encrypt(self, mk: bytes) -> dict:
#       sinh cặp (r, g^r) mới bằng generate_eg()
#       k = hmac_to_aes_key(compute_dh(r_private, self.gov_public_key), gov_encryption_data_str)
#       iv_gov = gen_random_salt()
#       c_gov  = encrypt_with_gcm(k, mk, iv_gov)
#       return {"v_gov": g^r (public), "c_gov": c_gov, "iv_gov": iv_gov}
# Phần A: send_message / receive_message và các hàm _kdf_*, _init_*
# ===============================================================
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
        self.my_keys = None


    def generate_certificate(self, username: str) -> dict:
        """
        Generate a certificate to be stored with the certificate authority.
        The certificate must contain the field "username".

        Inputs:
            username: str

        Returns:
            certificate: dict
        """
        self.my_keys = generate_eg()
        certificate = {"username": username, "public_key": self.my_keys["public"]}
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
        if not verify_with_ecdsa(self.ca_public_key, str(certificate), signature):
            raise ValueError("Tampering detected!")
        if not isinstance(certificate, dict) or "username" not in certificate or "public_key" not in certificate:
            raise ValueError("Invalid certificate format.")
        self.certs[certificate["username"]] = certificate

    def _gov_encrypt(self, mk: bytes) -> dict:
        gov_dh = generate_eg()
        shared_secret = compute_dh(gov_dh["private"], self.gov_public_key)
        gov_key = hmac_to_aes_key(shared_secret, gov_encryption_data_str)
        iv_gov = gen_random_salt()
        c_gov = encrypt_with_gcm(gov_key, mk, iv_gov)
        return {"v_gov": gov_dh["public"], "c_gov": c_gov, "iv_gov": iv_gov}


    def send_message(self, name: str, plaintext: str) -> tuple[dict, tuple[bytes, bytes]]:
        """
        Generate the message to be sent to another user.

        Inputs:
            name: str
            plaintext: str

        Returns:
            (header, ciphertext): tuple(dict, tuple(bytes, bytes))
        """
        # 0. Chưa có phiên thì khởi tạo, mình là người gửi đầu
        if name not in self.conns:
            self._init_as_sender(name)
        st = self.conns[name]

        # 1. Quay máy gửi một nấc -> mk cho tin này
        st["CKs"], mk = self._kdf_ck(st["CKs"])

        # 2. Tạo header đầy đủ (kể cả phần cho chính phủ) TRƯỚC khi mã hóa
        iv = gen_random_salt()
        header = {
            "dh_pub": st["DHs"]["public"],   # khóa công khai ratchet hiện tại
            "n": st["Ns"],                   # số thứ tự tin trong chain
            "receiver_iv": iv,
        }
        header.update(self._gov_encrypt(mk))  # thêm v_gov, c_gov, iv_gov

        # 3. Tăng bộ đếm
        st["Ns"] += 1

        # 4. Mã hóa, header làm AD
        ciphertext = encrypt_with_gcm(mk, plaintext, iv, str(header))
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
        header, ciphertext = message

        # 0. Chưa có phiên thì khởi tạo, mình là người nhận đầu
        is_new = name not in self.conns
        if is_new:
            self._init_as_receiver(name)
        st = dict(self.conns[name])          # làm trên bản sao, giải mã thành công mới lưu

        # 1. Thấy khóa công khai ratchet mới -> đối phương đã đổi lượt -> DH ratchet
        if header["dh_pub"] != st["DHr"]:
            self._dh_ratchet(st, header["dh_pub"])

        # 2. Quay máy nhận một nấc -> mk của tin này
        st["CKr"], mk = self._kdf_ck(st["CKr"])

        # 3. Giải mã, header làm AD (bị sửa / phát lại -> raise)
        try:
            plaintext = decrypt_with_gcm(mk, ciphertext, header["receiver_iv"], str(header))
        except Exception:
            if is_new:
                del self.conns[name]
            raise

        # 4. Thành công -> lưu state mới (khóa cũ bị ghi đè)
        st["Nr"] += 1
        self.conns[name] = st
        return plaintext

    def _kdf_ck(self, ck: bytes) -> tuple[bytes, bytes]:
        """ Symmetric ratchet: quay chain key 1 nac -> (ck',mk)"""
        mk = hmac_to_aes_key(ck, MK_CONST)
        ck_new = hmac_to_hmac_key(ck, CK_CONST)
        return ck_new, mk

    def _kdf_rk(self, rk: bytes, dh_out: bytes) -> tuple[bytes, bytes]:
        """ Dh ratchet: trong root key voi bi mat DH -> (rk moi, ck moi)"""
        rk_new, ck_new = hkdf(dh_out, rk, RK_INFO)
        return rk_new, ck_new

    def _init_as_sender(self, name: str) -> None:
        """RatchetInitAlice: người gửi tin đầu tiên."""
        their_pub = self.certs[name]["public_key"]
        rk0 = compute_dh(self.my_keys["private"], their_pub)          # SK
        dhs = generate_eg()                                           # cặp khóa ratchet mới
        rk, cks = self._kdf_rk(rk0, compute_dh(dhs["private"], their_pub))
        self.conns[name] = {"DHs": dhs, "DHr": their_pub, "RK": rk,
                            "CKs": cks, "CKr": None, "Ns": 0, "Nr": 0}

    def _init_as_receiver(self, name: str) -> None:
        """RatchetInitBob: người nhận tin đầu tiên."""
        their_pub = self.certs[name]["public_key"]
        rk0 = compute_dh(self.my_keys["private"], their_pub)          # SK
        self.conns[name] = {"DHs": self.my_keys, "DHr": None, "RK": rk0,
                            "CKs": None, "CKr": None, "Ns": 0, "Nr": 0}


    def _dh_ratchet(self, st: dict, their_pub: bytes) -> None:
        """DH ratchet: trộn 2 lần khi nhận khóa công khai ratchet mới của đối phương."""
        st["DHr"] = their_pub
        # Lần 1: khóa cũ của mình -> máy NHẬN (khớp máy gửi của đối phương)
        st["RK"], st["CKr"] = self._kdf_rk(st["RK"], compute_dh(st["DHs"]["private"], their_pub))
        # Lần 2: bốc khóa mới của mình -> máy GỬI
        st["DHs"] = generate_eg()
        st["RK"], st["CKs"] = self._kdf_rk(st["RK"], compute_dh(st["DHs"]["private"], their_pub))
        st["Ns"] = 0
        st["Nr"] = 0