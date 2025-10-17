from lxml import etree
from signxml import XMLSigner
from app.config.config import logger, app_config

class XMLSignerWithSHA1(XMLSigner):
    def check_deprecated_methods(self):
        pass

NSMAP = {
    "soap": "http://schemas.xmlsoap.org/soap/envelope/",
    "wsse": "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd",
    "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}

class SoapSamlProcessor:

    def __init__(self, soap_xml: str) -> None:
        parser = etree.XMLParser(remove_blank_text=True)
        self.root = etree.fromstring(soap_xml.encode("utf-8"), parser=parser)

        assertion = self.root.find(".//saml:Assertion", namespaces=NSMAP)
        if assertion is None:
            logger.info("not able to retrieve Assertion Object")
            raise ValueError("SAML Assertion not found in SOAP message")
        self.assertion = assertion
        self.assertion_id = (
                self.assertion.get("ID")
                or self.assertion.get("Id")
                or self.assertion.get("id")
        )
        parent = assertion.getparent()
        parent.remove(assertion)

    def strip_existing_assertion_signatures(self) -> "SoapSamlProcessor":
        sign_value= self.assertion.find(".//ds:SignatureValue", NSMAP)
        if sign_value is not None:
            print("signature  not received")
        sign_value.text = ""


    def sign_assertion(self) -> "SoapSamlProcessor":
        key_pem  = app_config.saml_private_key_file.read_text(encoding="utf-8")
        cert_pem = app_config.saml_cert_file.read_text(encoding="utf-8")

        signer = XMLSignerWithSHA1(signature_algorithm="rsa-sha1", digest_algorithm="sha1")

        signed = signer.sign(
            self.assertion,
            key=key_pem,
            cert=cert_pem,
            reference_uri=f"#{self.assertion_id}",
        )

        parent = self.assertion.getparent()
        parent.replace(self.assertion, signed)
        self.assertion = signed
        return self

    def build(self) -> str:
        return etree.tostring(self.root, encoding="utf-8", xml_declaration=False).decode("utf-8")












def strip_existing_assertions(soap_xml: str) -> str:

    parser = etree.XMLParser(remove_blank_text=True)
    root = parser.getroot()
    sig_value = root.find(".//SignatureValue", NSMAP)
    if sig_value is not None:
        print("signature value now received")
    sig_value.text=""

    return etree.tostring(root, encoding="utf-8", xml_declaration=False).decode("utf-8")

def sign_assertion(soap_xml: str) -> str:
    parser = etree.XMLParser(remove_blank_text=True)
    root = parser.getroot()
    assertion = root.find(".//Assertion", NSMAP)

    signer = XMLSignerWithSHA1(signature_algorithm="rsa-sha1", digest_algorithm="sha1")

    signed_assertion = signer.sign(
        assertion,
            key=app_config.saml_private_key_file,
            cert=app_config.saml_cert_file
    )
    xml_str = etree.tostring(signed_assertion, pretty_print=True).decode()
    return xml_str