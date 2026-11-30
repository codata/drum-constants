---
layout: layouts/chapter.njk
part: I
partTitle: "Part I — Foundations"
order: 3
title: "3. The 2019 SI Redefinition: From Artifacts to Computable Constants"
navTitle: "3. The 2019 SI Redefinition"
permalink: /chapters/03-2019-si-redefinition/
---

> Explore the interactive data comparison in the [2019 SI Redefinition Showcase](/si-redefinition/).

## The Pre-2019 Artifact Era

Prior to **May 20, 2019**, the International System of Units (SI) anchored electrical, thermal, and chemical metrology to macroscopic physical artifacts and idealized medium definitions:

- **Kilogram**: Defined by the mass of the International Prototype of the Kilogram (IPK) in Sèvres, forcing Planck's constant $h$ and Avogadro's constant $N_{\text{A}}$ to be determined experimentally.
- **Ampere**: Defined via the hypothetical infinite-wire Ampère force law, fixing vacuum magnetic permeability exactly at $\mu_0 = 4\pi \times 10^{-7}\ \text{N A}^{-2}$ (making $\varepsilon_0$ and $Z_0$ exact) while leaving the elementary charge $e$, Josephson constant $K_{\text{J}}$, and von Klitzing constant $R_{\text{K}}$ with experimental uncertainties.
- **Kelvin**: Defined by the triple point of water, leaving the Boltzmann constant $k$ and molar gas constant $R$ with measurement uncertainties.
- **Mole**: Defined by the mass of $^{12}\text{C}$, fixing $M(^{12}\text{C}) = 12 \times 10^{-3}\ \text{kg mol}^{-1}$ and $M_{\text{u}} = 10^{-3}\ \text{kg mol}^{-1}$ exactly.

In the **CODATA 2014** release, only **17 of 335** constants were exact.

## The 2017 Special Adjustment and May 20, 2019 Transition

To enable the 26th General Conference on Weights and Measures (CGPM, November 2018) to redefine the SI, the CODATA Task Group carried out the **2017 Special Adjustment** (Mohr et al., 2018; Newell et al., 2018), fixing exact numerical values for $h$, $e$, $k$, and $N_{\text{A}}$ effective **May 20, 2019** (BIPM 9th SI Brochure):

| Defining Constant | Symbol | Fixed Exact Value | Role Transition (2014 &rarr; 2018+) |
|---|---|---|---|
| Caesium-133 hyperfine splitting | $\Delta\nu_{\text{Cs}}$ | `9192631770` Hz | Defined the second since 1967 |
| Speed of light in vacuum | $c$ | `299792458` m s$^{-1}$ | Exact since 1983 |
| Planck constant | $h$ | `6.62607015e-34` J s | Measured ($u_r = 1.2\times 10^{-8}$) &rarr; **Defining** |
| Elementary charge | $e$ | `1.602176634e-19` C | Measured ($u_r = 6.1\times 10^{-9}$) &rarr; **Defining** |
| Boltzmann constant | $k$ | `1.380649e-23` J K$^{-1}$ | Measured ($u_r = 5.7\times 10^{-7}$) &rarr; **Defining** |
| Avogadro constant | $N_{\text{A}}$ | `6.02214076e23` mol$^{-1}$ | Measured ($u_r = 1.2\times 10^{-8}$) &rarr; **Defining** |
| Luminous efficacy ($540\ \text{THz}$) | $K_{\text{cd}}$ | `683` lm W$^{-1}$ | Exact since 1979 |

## What Gained Exactness, What Lost Exactness, and What Collapsed

1. **81 exact constants (`2018` and `2022`)**:
   - **11 constants remained exact** across `2014 → 2018` ($c$, $g_n$, standard atmosphere, standard-state pressure, $K_{\text{J-90}}$, $R_{\text{K-90}}$, etc.).
   - **61 previously measured constants became exact** in `2018`, including $\hbar$, $K_{\text{J}}$, $R_{\text{K}}$, $\Phi_0$, $G_0$, $F$, $R$, $N_{\text{A}} h$, $\sigma$, $b$, $b'$, Loschmidt's constant, and all eV/Hz/m$^{-1}$/K/kg/J energy equivalents.
   - **9 newly added constants in `2018` are exact**: $\Delta\nu_{\text{Cs}}$, $K_{\text{cd}}$, and the 7 conventional 1990 electrical ratios (`Volt90`, `Ohm90`, `Ampere90`, `Coulomb90`, `Farad90`, `Henry90`, `Watt90`).
2. **6 constants lost exactness**:
   - Removing the Ampère force law and $^{12}\text{C}$ mole shifted $\mu_0$, $\varepsilon_0$, $Z_0$, $4\pi\varepsilon_0$, $M_{\text{u}}$, and $M(^{12}\text{C})$ into `computed_derived` constants proportional to $\alpha$ or $R_\infty A_{\text{r}}(\text{e})/\alpha^2$.
3. **Dramatic uncertainty collapses**:
   - Eliminating $h$'s experimental uncertainty collapsed particle mass uncertainties: for example, [Electron Mass](/constants/ElectronMass/) improved from $u_r = 1.2 \times 10^{-8}$ (`2014`) to $u_r = 3.1 \times 10^{-10}$ (`2018`)—a nearly **40-fold** reduction.
