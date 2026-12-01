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

In Part III (Explore), every constant's [reference page](/constants/) documents its role, formula, upstream inputs, and downstream dependents.

## The Seven Defining Constants of the SI

Under the revised **International System of Units (SI)** adopted by the 26th General Conference on Weights and Measures (CGPM) and effective **May 20, 2019**, the entire system of measurement units is anchored to **seven exact defining constants**. Rather than defining units via physical artifacts (such as a platinum-iridium cylinder) or idealized laboratory setups, the SI fixes the numerical values of these seven constants of nature and derives every base and derived unit from them.

### Caesium-133 Hyperfine Transition Frequency

The unperturbed ground-state hyperfine transition frequency of the caesium-133 atom is fixed at $\Delta\nu_{\text{Cs}} = 9\,192\,631\,770\ \text{Hz}$. Adopted in 1967 to replace astronomical definitions of time, this atomic microwave resonance defines the **second (s)**—the most precisely realized of all SI base units—and underpins atomic clocks, GPS navigation, and global timekeeping (UTC). [View reference data](/constants/HyperfineTransitionFrequencyOfCs133/)

### Speed of Light in Vacuum

Fixed at exactly $c = 299\,792\,458\ \text{m s}^{-1}$ in 1983, the speed of light in vacuum links space and time through special relativity and defines the **metre (m)** as the distance light travels in vacuum in $1 / 299\,792\,458$ of a second. Fixing $c$ eliminated the need for a physical metre bar or krypton-86 wavelength standard and made time-of-flight laser interferometry a direct realization of length. [View reference data](/constants/SpeedOfLight/)

### Planck Constant

Named after Max Planck, who introduced it in 1900 to explain black-body radiation, the Planck constant $h = 6.626\,070\,15 \times 10^{-34}\ \text{J s}$ is the fundamental quantum of action relating a photon's energy to its frequency ($E = h\nu$). In 2019, fixing $h$ permanently retired the 1889 International Prototype of the Kilogram (IPK) and enabled the **kilogram (kg)** to be realized anywhere in the world using Kibble balances and silicon-sphere atom counting. [View reference data](/constants/PlanckConstant/)

### Elementary Charge

The elementary charge $e = 1.602\,176\,634 \times 10^{-19}\ \text{C}$ is the magnitude of the electric charge carried by a single proton (and, with opposite sign, a single electron). Fixing $e$ in 2019 replaced the hypothetical infinite-parallel-wires Ampère force definition of the **ampere (A)** and rendered the quantum electrical standards—the Josephson constant $K_{\text{J}} = 2e/h$ and von Klitzing constant $R_{\text{K}} = h/e^2$—exact. [View reference data](/constants/ElementaryCharge/)

### Boltzmann Constant

Named after Ludwig Boltzmann, $k = 1.380\,649 \times 10^{-23}\ \text{J K}^{-1}$ bridges the microscopic world of atomic kinetic energy and the macroscopic world of temperature and entropy ($S = k \ln W$). Fixing $k$ in 2019 redefined the **kelvin (K)** directly in terms of thermal energy, freeing thermometry from dependence on the isotopic purity of water at its triple point. [View reference data](/constants/BoltzmannConstant/)

### Avogadro Constant

Named after Amedeo Avogadro, $N_{\text{A}} = 6.022\,140\,76 \times 10^{23}\ \text{mol}^{-1}$ specifies the exact number of elementary entities (atoms, molecules, ions, or electrons) in one **mole (mol)**. Fixing $N_{\text{A}}$ in 2019 decoupled the mole from the mass of carbon-12 and made both the Faraday constant ($F = N_{\text{A}} e$) and the molar gas constant ($R = N_{\text{A}} k$) exact. [View reference data](/constants/AvogadroConstant/)

### Luminous Efficacy of Monochromatic Radiation

Fixed at $K_{\text{cd}} = 683\ \text{lm W}^{-1}$ in 1979 for monochromatic radiation of frequency $540 \times 10^{12}\ \text{Hz}$ (green-yellow light near the peak sensitivity of the human eye), $K_{\text{cd}}$ defines the **candela (cd)**—connecting radiometric power (watts) to photometric brightness perceived by human vision (lumens). [View reference data](/constants/LuminousEfficacy/)
