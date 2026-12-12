"""Hosted networking is environment-driven, complete, and validated."""

from __future__ import annotations

from pathlib import Path

import pytest

from labcairn.networking import NetworkingConfiguration, NetworkingRefusedError

pytestmark = pytest.mark.unit

VALID = {
    "LABCAIRN_HOSTED_ROOT": "hosted",
    "LABCAIRN_DOMAIN": "labcairn.example.com",
    "LABCAIRN_TLS_MODE": "proxy",
    "LABCAIRN_ALLOWED_ORIGINS": "https://labcairn.example.com",
}


def test_no_environment_keeps_local_first_mode() -> None:
    configuration = NetworkingConfiguration.from_environment({})
    assert configuration.hosted is False
    assert configuration.hosted_root is None
    assert configuration.public_origin is None
    assert configuration.allowed_origins == ()


def test_present_but_blank_variables_are_not_local_first_mode() -> None:
    with pytest.raises(NetworkingRefusedError) as refusal:
        NetworkingConfiguration.from_environment(dict.fromkeys(VALID, "  "))
    assert refusal.value.reason == "hosted_root_required"


def test_a_complete_environment_builds_the_proxy_configuration(tmp_path: Path) -> None:
    values = dict(VALID, LABCAIRN_HOSTED_ROOT=str(tmp_path))
    configuration = NetworkingConfiguration.from_environment(values)
    assert configuration.hosted is True
    assert configuration.hosted_root == tmp_path
    assert configuration.domain == "labcairn.example.com"
    assert configuration.tls_mode == "proxy"
    assert configuration.public_origin == "https://labcairn.example.com"
    assert configuration.allowed_origins == ("https://labcairn.example.com",)


@pytest.mark.parametrize("missing", sorted(VALID))
def test_a_partial_hosted_configuration_is_refused(missing: str) -> None:
    values = {name: value for name, value in VALID.items() if name != missing}
    with pytest.raises(NetworkingRefusedError) as refusal:
        NetworkingConfiguration.from_environment(values)
    assert refusal.value.reason.startswith("hosted_")


@pytest.mark.parametrize(
    ("variable", "value", "reason"),
    [
        ("LABCAIRN_DOMAIN", "https://labcairn.example.com", "hosted_domain_invalid"),
        ("LABCAIRN_DOMAIN", "localhost", "hosted_domain_invalid"),
        ("LABCAIRN_DOMAIN", "-bad.example.com", "hosted_domain_invalid"),
        ("LABCAIRN_TLS_MODE", "certificate", "hosted_tls_mode_invalid"),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "https://other.example.com",
            "hosted_allowed_origin_invalid",
        ),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "http://labcairn.example.com",
            "hosted_allowed_origin_invalid",
        ),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "https://labcairn.example.com/path",
            "hosted_allowed_origin_invalid",
        ),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "https://labcairn.example.com:8443",
            "hosted_allowed_origin_invalid",
        ),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "https://labcairn.example.com.evil.example",
            "hosted_allowed_origin_invalid",
        ),
        (
            "LABCAIRN_ALLOWED_ORIGINS",
            "https://labcairn.example.com,https://labcairn.example.com",
            "hosted_allowed_origins_duplicate",
        ),
    ],
)
def test_bad_hosted_values_have_named_refusals(variable: str, value: str, reason: str) -> None:
    with pytest.raises(NetworkingRefusedError) as refusal:
        NetworkingConfiguration.from_environment(dict(VALID, **{variable: value}))
    assert refusal.value.reason == reason


def test_additional_https_subdomain_origins_are_allowed() -> None:
    configuration = NetworkingConfiguration.from_environment(
        dict(
            VALID,
            LABCAIRN_ALLOWED_ORIGINS=(
                "https://labcairn.example.com, https://app.labcairn.example.com"
            ),
        )
    )
    assert configuration.allowed_origins == (
        "https://labcairn.example.com",
        "https://app.labcairn.example.com",
    )
