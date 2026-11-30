---
layout: layouts/chapter.njk
part: I
partTitle: "Part I — Foundations"
order: 1
title: "1. What Are Fundamental Physical Constants?"
navTitle: "1. What Are Constants?"
permalink: /chapters/01-what-are-constants/
---

Fundamental physical constants are the numerical anchors of physics, chemistry, and metrology. Quantities such as the speed of light in vacuum ($c$), the Planck constant ($h$), the elementary charge ($e$), and the Newtonian constant of gravitation ($G$) appear universally across equations describing nature—from subatomic particle interactions to cosmology and everyday engineering.

## Exact vs. Experimentally Measured Constants

Not all fundamental constants are known in the same way:

- **Exact constants** have zero measurement uncertainty ($u = 0$). In the modern International System of Units (SI), seven defining constants are fixed by convention to exact numerical values, and any quantity derived purely from them (such as the molar gas constant $R = N_{\text{A}} k$ or the Stefan–Boltzmann constant $\sigma$) is also exact.
- **Measured (or adjusted) constants** must be determined by physical experiment and carry a **standard uncertainty** $u(x)$, representing one standard deviation of the estimated value.

### Understanding Standard and Relative Uncertainty

When a constant is reported as $x$ with standard uncertainty $u(x)$, two complementary measures express its precision:

1. **Absolute standard uncertainty $u(x)$**: Expressed in the same physical unit as $x$ (for example, $m_{\text{e}} = 9.1093837139 \times 10^{-31}\ \text{kg}$ with $u = 2.8 \times 10^{-40}\ \text{kg}$).
2. **Relative standard uncertainty $u_r(x)$**: The dimensionless ratio

$$u_r(x) = \frac{u(x)}{|x|}$$

Relative uncertainty allows direct comparison across constants of wildly different scales: the Rydberg constant $R_\infty$ is known to roughly $1.1 \times 10^{-12}$, whereas the gravitational constant $G$ is known only to $2.2 \times 10^{-5}$—seven orders of magnitude less precise.

## An Interconnected Web of Physical Laws

Fundamental constants do not exist in isolation. Rather than measuring every constant independently, metrologists organize them into a **least-squares adjustment (LSA)** network:

- **Defining** (`defining`): Exact baseline constants fixed by the SI or international convention.
- **Computed Exact** (`computed_exact`): Exact algebraic combinations of defining constants (e.g., $\hbar = h/(2\pi)$, $K_{\text{J}} = 2e/h$).
- **Adjusted** (`adjusted`): Independent experimental or theoretical inputs fitted by the CODATA Task Group (e.g., $\alpha$, $R_\infty$, $G$, relative atomic masses).
- **Computed Derived** (`computed_derived`): Constants algebraically derived from defining and adjusted inputs, propagating their uncertainties (e.g., $m_{\text{e}} = 2 h R_\infty / (c \alpha^2)$).

In Part V of this book, every constant's [reference page](/constants/) documents its role, formula, upstream inputs, and downstream dependents.
