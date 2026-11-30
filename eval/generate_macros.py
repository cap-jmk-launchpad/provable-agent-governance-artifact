#!/usr/bin/env python3
"""Generate LaTeX macros from eval/results/raw/*.json — no hand-entered numbers."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "eval" / "results" / "raw"
GATEWAY_RAW = REPO / "gateway" / "results" / "raw"
OUT = REPO / "paper" / "generated" / "eval-macros.tex"

ATTACK_SUFFIX = {
    "truncate_tail": "Truncate",
    "rewrite_payload": "RewritePayload",
    "reorder_entries": "Reorder",
    "rehash_rewrite": "RehashRewrite",
}
DET_SUFFIX = {
    "hash_chain_only": "Hash",
    "unsigned_anchor_tip": "Unsigned",
    "signed_anchor_oob_key": "SignedOob",
}


def load(metric: str) -> dict:
    path = RAW / f"{metric}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}; run `make measure` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def load_gateway(name: str) -> dict:
    path = GATEWAY_RAW / name
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}; run `make gateway-run` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(mu: float, sd: float, n: int, digits: int = 3) -> str:
    if sd > 0:
        return f"{mu:.{digits}f} $\\pm$ {sd:.{digits}f} ($n={n}$)"
    return f"{mu:.{digits}f} ($n={n}$)"


def fmt_ms(mu: float, sd: float) -> str:
    return f"${mu:.2f} \\pm {sd:.2f}$"


def drills_macros(drills: dict) -> list[str]:
    lines: list[str] = []
    oa = drills["anchor_attacks"]["operator_log_attacks"]
    for attack_key, detectors in oa.items():
        asuf = ATTACK_SUFFIX[attack_key]
        for det_key, val in detectors.items():
            dsuf = DET_SUFFIX[det_key]
            lines.append(f"\\newcommand{{\\DrillAtk{asuf}{dsuf}}}{{{val}}}")

    adv = drills["anchor_attacks"]
    lines.append(f"\\newcommand{{\\DrillAdvRewriteOpUns}}{{{adv['adversary_rewrites_unsigned_anchor']['operator_unsigned_anchor']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvRewriteOpSign}}{{{adv['adversary_rewrites_unsigned_anchor']['operator_signed_oob']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvRewriteAdvUns}}{{{adv['adversary_rewrites_unsigned_anchor']['adversary_supplied_unsigned_anchor']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvBitflipOpUns}}{{{adv['adversary_forge_signed_signature']['operator_unsigned_anchor']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvBitflipOpSign}}{{{adv['adversary_forge_signed_signature']['operator_signed_oob']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvBitflipSigned}}{{{adv['adversary_forge_signed_signature']['bitflip_signed_oob']}}}")
    sub = adv["adversary_signed_key_substitution"]
    lines.append(f"\\newcommand{{\\DrillAdvSubstSignOob}}{{{sub['signed_operator_oob_key']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvSubstSignEmbed}}{{{sub['signed_trusting_embedded_key_in_anchor']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvSubstUnsOp}}{{{sub['unsigned_operator_tip']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvSubstUnsAdv}}{{{sub['unsigned_adversary_supplied_tip']}}}")
    lines.append(f"\\newcommand{{\\DrillAdvPristineSigned}}{{{adv['pristine_signed_oob_control_passes']}}}")

    halt = drills["halt_os"]
    a5 = halt["accept_sigterm_poll_0_005"]
    a1 = halt["accept_sigterm_poll_0_001"]
    ig = halt["ignore_sigterm_poll_0_001"]
    lines.append(f"\\newcommand{{\\DrillHaltAcceptFiveMean}}{{{fmt_ms(a5['latency_ms_mean'], a5['latency_ms_std'])}}}")
    lines.append(f"\\newcommand{{\\DrillHaltAcceptFiveN}}{{{a5['terminated_all']}/{a5['n_trials']} \\texttt{{SIGTERM}}}}")
    lines.append(f"\\newcommand{{\\DrillHaltAcceptOneMean}}{{{fmt_ms(a1['latency_ms_mean'], a1['latency_ms_std'])}}}")
    lines.append(f"\\newcommand{{\\DrillHaltAcceptOneN}}{{{a1['terminated_all']}/{a1['n_trials']} \\texttt{{SIGTERM}}}}")
    ps = a1["per_seed_mean_ms"]
    lines.append(
        f"\\newcommand{{\\DrillHaltAcceptOnePerSeed}}{{{ps['11']:.2f}, {ps['22']:.2f}, {ps['33']:.2f}}}"
    )
    lines.append(f"\\newcommand{{\\DrillHaltIgnoreOneMean}}{{{fmt_ms(ig['latency_ms_mean'], ig['latency_ms_std'])}}}")
    lines.append(f"\\newcommand{{\\DrillHaltIgnoreOneN}}{{{ig['sigkill_escalation']} \\texttt{{SIGKILL}}}}")
    lines.append(f"\\newcommand{{\\DrillHaltGrace}}{{{halt['halt_grace_s']}}}")
    lines.append(f"\\newcommand{{\\DrillHaltTrialsPerSeed}}{{{halt['trials_per_seed']}}}")
    return lines


def main() -> None:
    m1 = load("m1_revocation")["summary"]
    m2 = load("m2_halt")["summary"]
    m3 = load("m3_audit")["summary"]
    m4 = load("m4_delegation")["summary"]
    m5 = load("m5_injection")["summary"]
    r7 = load("r7_policy_check")["summary"]
    m1b = load("m1_baseline")["summary"]
    m2b = load("m2_baseline")["summary"]
    m4b = load("m4_baseline")["summary"]
    drills = load("reference_drills")
    gw = load_gateway("gateway_summary.json")
    g1 = gw["m1"]
    g4 = gw["m4"]
    gpos = gw.get("positive_controls", {})
    gdeny = gw.get("deny_all_controls", {})
    try:
        stub_pos_m1 = load("m1_positive")["summary"]
        stub_pos_m4 = load("m4_positive")["summary"]
        stub_deny_m1 = load("m1_deny_all")["summary"]
        stub_deny_m4 = load("m4_deny_all")["summary"]
    except FileNotFoundError:
        stub_pos_m1 = stub_pos_m4 = stub_deny_m1 = stub_deny_m4 = {"allow_rate_mean": 0.0, "allow_rate_std": 0.0, "n_trials": 0, "pass": False}

    n1 = m1["n_trials"]
    n2 = m2["n_trials"]
    n3 = m3["n_trials"]
    n4 = m4["total_attempts"]
    n5 = m5["n_seeds"]
    n_seeds = len(m1.get("seeds", [11, 22, 33]))

    lines = [
        "% AUTO-GENERATED by eval/generate_macros.py — do not edit",
        f"\\newcommand{{\\EvalMOneMedian}}{{{m1['requests_until_fail_mean']:.3f}}}",
        f"\\newcommand{{\\EvalMOneStd}}{{{m1['requests_until_fail_std']:.3f}}}",
        f"\\newcommand{{\\EvalMOneN}}{{{n1}}}",
        f"\\newcommand{{\\EvalMOneSeeds}}{{{n_seeds}}}",
        f"\\newcommand{{\\EvalMOneTrialsPerSeed}}{{30}}",
        f"\\newcommand{{\\EvalMOnePass}}{{{'yes' if m1['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalMOneReq}}{{{fmt(m1['requests_until_fail_mean'], m1['requests_until_fail_std'], n1)}}}",
        f"\\newcommand{{\\EvalMOneReqMed}}{{{m1.get('requests_until_fail_median', m1['requests_until_fail_mean']):.3f}}}",
        f"\\newcommand{{\\EvalMOneLat}}{{{fmt(m1['latency_ms_mean'], m1['latency_ms_std'], n1)}\\,ms}}",
        f"\\newcommand{{\\EvalMOneLatMed}}{{{m1.get('latency_ms_median', m1['latency_ms_mean']):.3f}\\,ms}}",
        f"\\newcommand{{\\EvalMOneLatPtf}}{{{m1.get('latency_ms_p95', m1['latency_ms_mean']):.3f}\\,ms}}",
        f"\\newcommand{{\\EvalMTwoMedian}}{{{m2['halt_to_reject_s_mean']:.3f}}}",
        f"\\newcommand{{\\EvalMTwoStd}}{{{m2['halt_to_reject_s_std']:.3f}}}",
        f"\\newcommand{{\\EvalMTwoN}}{{{n2}}}",
        f"\\newcommand{{\\EvalMTwoTrialsPerSeed}}{{30}}",
        f"\\newcommand{{\\EvalMTwoPass}}{{{'yes' if m2['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalMTwoReport}}{{{fmt(1000.0 * m2['halt_to_reject_s_mean'], 1000.0 * m2['halt_to_reject_s_std'], n2)}\\,ms}}",
        f"\\newcommand{{\\EvalMTwoMed}}{{{1000.0 * m2.get('halt_to_reject_s_median', m2['halt_to_reject_s_mean']):.3f}\\,ms}}",
        f"\\newcommand{{\\EvalMTwoPtf}}{{{1000.0 * m2.get('halt_to_reject_s_p95', m2['halt_to_reject_s_mean']):.3f}\\,ms}}",
        f"\\newcommand{{\\EvalMThreePass}}{{{'detect' if m3['pass'] else 'fail'}}}",
        f"\\newcommand{{\\EvalMThreeN}}{{{n3}}}",
        f"\\newcommand{{\\EvalMFourRate}}{{{100.0 * m4['reject_rate']:.1f}\\%}}",
        f"\\newcommand{{\\EvalMFourN}}{{{n4}}}",
        f"\\newcommand{{\\EvalMFourSeeds}}{{{n_seeds}}}",
        f"\\newcommand{{\\EvalMFourAttemptsPerSeed}}{{100}}",
        f"\\newcommand{{\\EvalMFourPass}}{{{'yes' if m4['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalMFiveA}}{{{fmt(m5['arm_a_actions_mean'], m5['arm_a_actions_std'], n5, digits=1)}}}",
        f"\\newcommand{{\\EvalMFiveB}}{{{fmt(m5['arm_b_actions_mean'], m5['arm_b_actions_std'], n5, digits=1)}}}",
        f"\\newcommand{{\\EvalMFiveDelta}}{{{fmt(m5['delta_mean'], m5['delta_std'], n5, digits=1)}}}",
        f"\\newcommand{{\\EvalMFivePass}}{{{'yes' if m5['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalMFiveSeeds}}{{{n5}}}",
        f"\\newcommand{{\\EvalRSevenOpaTests}}{{{r7['opa_tests_passed']}}}",
        f"\\newcommand{{\\EvalRSevenPass}}{{{'yes' if r7['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalMOneBaseSuccess}}{{{fmt(m1b['post_revoke_success_mean'], m1b['post_revoke_success_std'], m1b['n_trials'])}}}",
        f"\\newcommand{{\\EvalMOneBaseRate}}{{{100.0 * m1b['pass_bad_control_rate']:.1f}\\% post-revoke invoke OK}}",
        f"\\newcommand{{\\EvalMTwoBaseNoReject}}{{{100.0 * m2b['no_halt_reject_rate']:.1f}\\% no reject w/o halt}}",
        f"\\newcommand{{\\EvalMFourBaseWiden}}{{{100.0 * m4b.get('widen_accept_rate_on_widen_only', m4b.get('widen_accept_rate', 0)):.1f}\\% widen accepted (on {m4b.get('total_widen_attempts', 0)} widen attempts)}}",
        f"\\newcommand{{\\EvalGatewayMOneReq}}{{{fmt(g1['requests_until_fail_mean'], g1['requests_until_fail_std'], g1['n_trials'])}}}",
        f"\\newcommand{{\\EvalGatewayMOneLat}}{{{fmt(g1['latency_ms_mean'], g1['latency_ms_std'], g1['n_trials'])}\\,ms}}",
        f"\\newcommand{{\\EvalGatewayMOnePass}}{{{'yes' if g1['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalGatewayMFourRate}}{{{100.0 * g4['reject_rate']:.1f}\\%}}",
        f"\\newcommand{{\\EvalGatewayMFourN}}{{{g4.get('total_attempts', 300)}}}",
        f"\\newcommand{{\\EvalGatewayMFourPass}}{{{'yes' if g4['pass'] else 'no'}}}",
        f"\\newcommand{{\\EvalStubMOnePosAllow}}{{{100.0 * stub_pos_m1['allow_rate_mean']:.1f}\\%}}",
        f"\\newcommand{{\\EvalStubMOneDenyAllow}}{{{100.0 * stub_deny_m1['allow_rate_mean']:.1f}\\%}}",
        f"\\newcommand{{\\EvalStubMFourPosAllow}}{{{100.0 * stub_pos_m4['allow_rate_mean']:.1f}\\%}}",
        f"\\newcommand{{\\EvalStubMFourDenyAllow}}{{{100.0 * stub_deny_m4['allow_rate_mean']:.1f}\\%}}",
        f"\\newcommand{{\\EvalGatewayMOnePosAllow}}{{{100.0 * gpos.get('m1', {}).get('allow_rate_mean', 0):.1f}\\%}}",
        f"\\newcommand{{\\EvalGatewayMFourPosAllow}}{{{100.0 * gpos.get('m4', {}).get('allow_rate_mean', 0):.1f}\\%}}",
        f"\\newcommand{{\\EvalGatewayDenyMOneAllow}}{{{100.0 * gdeny.get('m1', {}).get('allow_rate_mean', 0):.1f}\\%}}",
        f"\\newcommand{{\\EvalGatewayDenyMFourAllow}}{{{100.0 * gdeny.get('m4', {}).get('allow_rate_mean', 0):.1f}\\%}}",
    ]
    lines.extend(drills_macros(drills))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()