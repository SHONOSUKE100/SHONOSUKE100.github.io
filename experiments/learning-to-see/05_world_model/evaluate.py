"""Evaluate the trained predictor: rollouts, occlusion, and linear probes of its hidden state.

Run: python evaluate.py [seed]   (writes results/05_eval-<seed>.json and results/05_examples-<seed>.npz)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.decomposition import PCA
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import RESULTS, device, seed_everything, write_json  # noqa: E402

from model import OBSERVED, Predictor  # noqa: E402
from physics import FRAMES, OOD_GRAVITY, dataset  # noqa: E402

HERE = Path(__file__).resolve().parent


def run(model, frames: np.ndarray, observed: int, dev, batch: int = 250):
    preds, states = [], []
    with torch.no_grad():
        for i in range(0, len(frames), batch):
            logits, h = model(torch.tensor(frames[i:i + batch]).to(dev), observed)
            preds.append(torch.sigmoid(logits).cpu().numpy())
            states.append(h.cpu().numpy())
    return np.concatenate(preds), np.concatenate(states)


def centroid(frame: np.ndarray, threshold: float = 0.15):
    """Ball position from a frame: the ball is the only saturated colour (the wall is grey)."""
    w = frame.max(0) - frame.min(0)
    w = np.where(w > threshold, w, 0)
    if w.sum() < 1.0:
        return None
    yy, xx = np.mgrid[0:frame.shape[1], 0:frame.shape[2]] + 0.5
    return np.array([(w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()])


def rollout_errors(preds, data, size=32):
    """Pixel error of the imagined ball position at each horizon after the observed frames, with baselines."""
    horizons = FRAMES - OBSERVED
    model_err = [[] for _ in range(horizons)]
    const_err = [[] for _ in range(horizons)]
    stay_err = [[] for _ in range(horizons)]
    missing = np.zeros(horizons)
    counted = np.zeros(horizons)
    for i in range(len(preds)):
        s = data["states"][i]
        p_last, p_prev = s[OBSERVED - 1, :2], s[OBSERVED - 2, :2]
        for k in range(horizons):
            t = OBSERVED + k
            if data["hidden"][i, t]:
                continue
            truth = s[t, :2]
            counted[k] += 1
            c = centroid(preds[i, t - 1])
            if c is None:
                missing[k] += 1
                continue
            model_err[k].append(np.linalg.norm(c - truth))
            const_err[k].append(np.linalg.norm(np.clip(p_last + (k + 1) * (p_last - p_prev), 0, size) - truth))
            stay_err[k].append(np.linalg.norm(p_last - truth))
    med = lambda xs: [float(np.median(x)) if x else None for x in xs]  # noqa: E731
    return {"model": med(model_err), "constant_velocity": med(const_err), "stay": med(stay_err),
            "ball_missing_rate": (missing / np.maximum(counted, 1)).tolist()}


def probe_targets(data):
    s = data["states"]
    t = np.arange(2, FRAMES - 1)  # skip the first frames, where velocity cannot be seen yet; states stop at frame T-2
    return s[:, t], t


def fit_probe(h_train, y_train, h_test, y_test):
    probe = RidgeCV(alphas=np.logspace(-3, 3, 13)).fit(h_train, y_train)
    pred = probe.predict(h_test).reshape(len(y_test), -1)
    return [float(r2_score(y_test[:, j], pred[:, j])) for j in range(y_test.shape[1])], pred


def probes(states_tr, data_tr, states_te, data_te):
    """Linear read-outs of position, velocity (per frame) and gravity, bounciness (per video) from hidden states."""
    out = {}
    y_tr, t = probe_targets(data_tr)
    y_te, _ = probe_targets(data_te)
    # states[:, k] is the hidden state after seeing frame k.
    h_tr, h_te = states_tr[:, t].reshape(-1, states_tr.shape[-1]), states_te[:, t].reshape(-1, states_te.shape[-1])
    r2, pred = fit_probe(h_tr, y_tr.reshape(-1, 4), h_te, y_te.reshape(-1, 4))
    out["state_r2"] = dict(zip(["x", "y", "vx", "vy"], r2))
    hidden_te = data_te["hidden"][:, t].reshape(-1)
    yt = y_te.reshape(-1, 4)
    out["state_r2_hidden_frames"] = dict(zip(["x", "y", "vx", "vy"], [float(r2_score(yt[hidden_te, j], pred[hidden_te, j])) for j in range(4)])) if hidden_te.any() else None
    out["hidden_frames"] = int(hidden_te.sum())
    sample = np.random.default_rng(0).choice(len(yt), 1500, replace=False)
    out["velocity_scatter"] = {"true": yt[sample][:, 3].round(3).tolist(), "pred": pred[sample][:, 3].round(3).tolist()}
    for name, col, step in (("gravity", 0, OBSERVED - 1), ("restitution", 1, FRAMES - 2)):
        r2, _ = fit_probe(states_tr[:, step], data_tr["physics"][:, [col]], states_te[:, step], data_te["physics"][:, [col]])
        out[f"{name}_r2"] = r2[0]
    return out


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    dev = device()
    trained = Predictor().to(dev)
    trained.load_state_dict(torch.load(HERE / "checkpoints" / f"predictor-{seed}.pt", map_location=dev))
    seed_everything(seed)
    untrained = Predictor().to(dev)
    for m in (trained, untrained):
        m.eval()
    test = dataset(1000, 200)
    ood = dataset(1000, 300, OOD_GRAVITY)
    probe_train = dataset(3000, 500)
    result = {"seed": seed}

    # 1. Next-frame prediction with every frame observed, against copying the last frame.
    preds_tf, _ = run(trained, test["frames"], FRAMES, dev)
    truth = test["frames"][:, 1:]
    result["next_frame_mse"] = {"model": float(((preds_tf - truth) ** 2).mean()), "copy_last": float(((test["frames"][:, :-1] - truth) ** 2).mean())}

    # 2. Imagined futures: observe 8 frames, then run on its own predictions.
    preds_test, states_test = run(trained, test["frames"], OBSERVED, dev)
    preds_ood, _ = run(trained, ood["frames"], OBSERVED, dev)
    result["rollout"] = {"test": rollout_errors(preds_test, test), "ood_gravity": rollout_errors(preds_ood, ood)}

    # 3. Linear probes of the hidden state, trained vs untrained network, with all frames observed.
    _, s_tr = run(trained, probe_train["frames"], FRAMES, dev)
    _, s_te = run(trained, test["frames"], FRAMES, dev)
    _, u_tr = run(untrained, probe_train["frames"], FRAMES, dev)
    _, u_te = run(untrained, test["frames"], FRAMES, dev)
    result["probe"] = {"trained": probes(s_tr, probe_train, s_te, test), "untrained": probes(u_tr, probe_train, u_te, test)}

    # 4. Occlusion: when the ball is behind the wall in frame t and visible in t+1, where does the model draw it?
    reappear, baseline = [], []
    for i in range(len(test["frames"])):
        for t in range(1, FRAMES - 1):
            if test["hidden"][i, t] and not test["hidden"][i, t + 1]:
                c = centroid(preds_tf[i, t])
                last_seen = next((test["states"][i, k, :2] for k in range(t - 1, -1, -1) if not test["hidden"][i, k]), None)
                if c is not None and last_seen is not None:
                    reappear.append(np.linalg.norm(c - test["states"][i, t + 1, :2]))
                    baseline.append(np.linalg.norm(last_seen - test["states"][i, t + 1, :2]))
    result["reappearance"] = {"events": len(reappear), "model_median_px": float(np.median(reappear)), "last_seen_median_px": float(np.median(baseline))}

    # 5. Latent trajectories for the figure: PCA of hidden states over time for a few videos.
    pca = PCA(2, random_state=0).fit(s_te.reshape(-1, s_te.shape[-1]))
    result["latent"] = {"xy": [pca.transform(s_te[i]).round(3).tolist() for i in range(6)],
                        "y": [test["states"][i, :-1, 1].round(2).tolist() for i in range(6)],
                        "explained": pca.explained_variance_ratio_.round(3).tolist()}

    # Example videos for the animations: plain bounces, and videos with the wall.
    occluded = [i for i in range(len(test["frames"])) if test["hidden"][i, OBSERVED:].any()][:3]
    plain = [i for i in range(len(test["frames"])) if not test["hidden"][i].any()][:3]
    ood_ids = list(range(3))
    np.savez_compressed(RESULTS / f"05_examples-{seed}.npz",
                        test_truth=(test["frames"][plain + occluded] * 255).astype(np.uint8),
                        test_pred=(preds_test[plain + occluded] * 255).astype(np.uint8),
                        tf_truth=(test["frames"][occluded] * 255).astype(np.uint8),
                        tf_pred=(preds_tf[occluded] * 255).astype(np.uint8),
                        ood_truth=(ood["frames"][ood_ids] * 255).astype(np.uint8),
                        ood_pred=(preds_ood[ood_ids] * 255).astype(np.uint8))
    write_json(f"05_eval-{seed}.json", result)
    print({k: v for k, v in result.items() if k not in ("latent", "probe")})
    for kind in ("trained", "untrained"):
        p = result["probe"][kind]
        print(kind, {k: v for k, v in p.items() if k != "velocity_scatter"})


if __name__ == "__main__":
    main()
