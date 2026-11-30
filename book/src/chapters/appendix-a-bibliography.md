---
layout: layouts/chapter.njk
part: Appendix
partTitle: "Appendices"
order: 14
title: "Appendix A: Primary Bibliography"
navTitle: "A. Bibliography"
permalink: /chapters/appendix-a-bibliography/
---

Key peer-reviewed adjustments, international standards, and vocabulary specifications referenced throughout this publication:

{% for ref in bibliography %}
- **{{ ref.authors }} ({{ ref.year }})**. *"{{ ref.title }}."* {{ ref.venue }}.{% if ref.doi %} DOI: `{{ ref.doi }}`.{% endif %} [Link]({{ ref.url }})
{% endfor %}
