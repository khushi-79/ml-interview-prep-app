# ML Fundamentals — Reference Notes

## Optimization Algorithms

### SGD with Momentum
Standard SGD updates weights with `w = w - lr * grad`. Momentum adds an exponentially weighted moving average of past gradients:
```
v_t = beta * v_{t-1} + (1-beta) * grad_t
w_t = w_{t-1} - lr * v_t
```
Momentum smooths oscillations in ravine-shaped loss surfaces and accelerates convergence along consistent gradient directions.

### Adam (Adaptive Moment Estimation)
Adam tracks both first moment (mean of gradients, m_t) and second moment (mean of squared gradients, v_t):
```
m_t = beta1 * m_{t-1} + (1 - beta1) * g_t
v_t = beta2 * v_{t-1} + (1 - beta2) * g_t^2
m_hat = m_t / (1 - beta1^t)
v_hat = v_t / (1 - beta2^t)
w_t = w_{t-1} - lr * m_hat / (sqrt(v_hat) + eps)
```
The per-parameter adaptive learning rate divides by `sqrt(v_hat)`, giving larger steps for sparse gradients and smaller steps for frequent ones.

### L2 Regularization vs Weight Decay
In SGD, L2 regularization (adding `lambda/2 * ||w||^2` to loss) is mathematically equivalent to weight decay (`w = w - lr * lambda * w`). Both produce: `grad_regularized = grad + lambda * w`.

### Why Adam + L2 Regularization Fails (The AdamW Fix)
In Adam, the gradient `grad + lambda * w` enters both `m_t` and `v_t`. The adaptive step `m_hat / sqrt(v_hat)` rescales the regularization term by `1/sqrt(v_hat)`. Weights with historically large/frequent gradients get a large `v_hat`, which *reduces* the effective weight decay on those weights. Weights with rare gradients get a small `v_hat`, which *amplifies* weight decay. This is backwards: active weights escape regularization while dormant weights get over-penalized.

**AdamW** (Loshchilov & Hutter, 2019) decouples weight decay from the gradient:
```
w_t = w_{t-1} - lr * (m_hat / (sqrt(v_hat) + eps)) - lr * lambda * w_{t-1}
```
The weight decay `lambda * w` is applied directly to the parameter, independent of moment estimates. This restores proper regularization and dramatically improves generalization in Transformers and deep CNNs.

**Practical note:** AdamW typically requires higher weight decay values (0.01–0.1) compared to Adam with L2 (0.0001–0.001).

---

## Evaluation Metrics Under Class Imbalance

### ROC-AUC Limitations
ROC curves plot True Positive Rate (TPR = TP/(TP+FN)) against False Positive Rate (FPR = FP/(FP+TN)). When True Negatives dominate (e.g., 99.9% negative in fraud detection), adding thousands of False Positives barely moves FPR because TN dwarfs FP in the denominator. Result: ROC-AUC can remain misleadingly high (>0.95) even when the model generates massive false alarms.

### Why PR-AUC Is Better for Imbalanced Data
Precision-Recall curves plot Precision (TP/(TP+FP)) vs Recall (TP/(TP+FN)). Precision directly exposes False Positives relative to True Positives — no TN dilution. A model producing 10,000 false alarms on 100 true positives yields Precision ≈ 0.01, clearly signaling poor performance.

**Baseline comparison:**
- ROC-AUC baseline is always 0.5 (random classifier)
- PR-AUC baseline equals the positive class prevalence (e.g., 0.001 for 0.1% fraud)

---

## Generalization Theory

### Bias-Variance Tradeoff (Classical View)
- **Underfitting (high bias):** Model too simple, misses patterns
- **Optimal complexity:** Minimizes total test error
- **Overfitting (high variance):** Model memorizes noise, test error rises

### Deep Double Descent
Modern deep learning challenges the classical U-shaped test error curve. **Double descent** shows three regimes:

1. **Under-parameterized:** Classical bias-variance tradeoff applies. Test error first decreases then rises.
2. **Interpolation threshold:** When model capacity ≈ dataset constraints, the model barely fits all data including noise. High parameter sensitivity causes a sharp test error spike.
3. **Over-parameterized:** Beyond the threshold, test error drops again. With vastly more parameters than samples, many interpolating solutions exist. Gradient descent's implicit regularization (minimum-norm solution) selects smooth functions that generalize well.

**Key insight:** The interpolation peak is caused by high effective model complexity variance at the critical boundary. Explicit regularization (weight decay, early stopping, dropout) can smooth or eliminate this peak.

Double descent manifests across three axes: model-wise (more parameters), epoch-wise (more training iterations), and sample-wise (more data can temporarily hurt before helping).
