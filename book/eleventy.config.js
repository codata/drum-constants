const { HtmlBasePlugin } = require("@11ty/eleventy");
const markdownItAnchor = require("markdown-it-anchor");
const markdownItLinkAttributes = require("markdown-it-link-attributes");
const katex = require("katex");
const yaml = require("js-yaml");

function renderMathInMarkdown(md) {
    // Minimal, reliable KaTeX inline ($...$) and display ($$...$$) plugin for markdown-it
    const inlineRule = (state, silent) => {
        if (state.src[state.pos] !== "$") return false;
        if (state.src[state.pos + 1] === "$") return false;
        const start = state.pos + 1;
        let match = start;
        while ((match = state.src.indexOf("$", match)) !== -1) {
            if (state.src[match - 1] !== "\\") break;
            match += 1;
        }
        if (match === -1) return false;
        const content = state.src.slice(start, match);
        if (!content || /^\s|\s$/.test(content)) return false;
        if (!silent) {
            const token = state.push("math_inline", "math", 0);
            token.content = content;
            token.markup = "$";
        }
        state.pos = match + 1;
        return true;
    };

    const blockRule = (state, startLine, endLine, silent) => {
        let pos = state.bMarks[startLine] + state.tShift[startLine];
        let max = state.eMarks[startLine];
        if (pos + 2 > max || state.src.slice(pos, pos + 2) !== "$$") return false;
        pos += 2;
        let firstLine = state.src.slice(pos, max);
        if (silent) return true;
        let nextLine = startLine;
        let lastLine = "";
        let found = false;
        if (firstLine.trim().endsWith("$$") && firstLine.trim().length > 2) {
            firstLine = firstLine.trim().slice(0, -2);
            found = true;
        } else {
            while (nextLine + 1 < endLine) {
                nextLine += 1;
                const linePos = state.bMarks[nextLine] + state.tShift[nextLine];
                const lineMax = state.eMarks[nextLine];
                const lineText = state.src.slice(linePos, lineMax);
                if (lineText.trim().endsWith("$$")) {
                    lastLine = lineText.trim().slice(0, -2);
                    found = true;
                    break;
                }
            }
        }
        if (!found) return false;
        const lines = [firstLine];
        for (let i = startLine + 1; i < nextLine; i++) {
            lines.push(state.src.slice(state.bMarks[i], state.eMarks[i]));
        }
        if (nextLine > startLine) lines.push(lastLine);
        const token = state.push("math_block", "math", 0);
        token.block = true;
        token.content = lines.join("\n").trim();
        token.map = [startLine, nextLine + 1];
        state.line = nextLine + 1;
        return true;
    };

    md.inline.ruler.after("escape", "math_inline", inlineRule);
    md.block.ruler.after("blockquote", "math_block", blockRule, {
        alt: ["paragraph", "reference", "blockquote", "list"],
    });

    md.renderer.rules.math_inline = (tokens, idx) => {
        try {
            return katex.renderToString(tokens[idx].content, { throwOnError: false, displayMode: false });
        } catch {
            return `<code>${tokens[idx].content}</code>`;
        }
    };
    md.renderer.rules.math_block = (tokens, idx) => {
        try {
            return `<div class="my-4 overflow-x-auto">${katex.renderToString(tokens[idx].content, {
                throwOnError: false,
                displayMode: true,
            })}</div>`;
        } catch {
            return `<pre><code>${tokens[idx].content}</code></pre>`;
        }
    };
}

/** @param {import("@11ty/eleventy").UserConfig} eleventyConfig */
module.exports = function (eleventyConfig) {
    eleventyConfig.addDataExtension("yaml", (contents) => yaml.load(contents));
    eleventyConfig.addDataExtension("yml", (contents) => yaml.load(contents));
    eleventyConfig.addPlugin(HtmlBasePlugin);

    eleventyConfig.amendLibrary("md", (mdLib) => {
        mdLib.use(renderMathInMarkdown);
        mdLib.use(markdownItAnchor, {
            level: [2, 3],
        });
        mdLib.use(markdownItLinkAttributes, {
            matcher(href) {
                if (/^https?:\/\//i.test(href)) return true;
                return /^\/(constants|groups|si-redefinition|units|taxonomy|quality|history)(\/|$)/.test(href);
            },
            attrs: { target: "_blank", rel: "noopener noreferrer" },
        });
    });

    // Passthrough static assets & offline KaTeX CSS/fonts
    eleventyConfig.addPassthroughCopy({ "src/assets": "assets" });
    eleventyConfig.addPassthroughCopy({ "node_modules/katex/dist/katex.min.css": "assets/katex/katex.min.css" });
    eleventyConfig.addPassthroughCopy({ "node_modules/katex/dist/fonts": "assets/katex/fonts" });

    // Filters
    eleventyConfig.addFilter("katex", (tex, displayMode = false) => {
        if (!tex) return "";
        try {
            return katex.renderToString(String(tex), { throwOnError: false, displayMode: Boolean(displayMode) });
        } catch {
            return String(tex);
        }
    });

    eleventyConfig.addFilter("json", (val) => JSON.stringify(val));

    eleventyConfig.addFilter("explorerJson", (constants) => {
        const slim = (constants || []).map((c) => ({
            id: c.id,
            name: c.name,
            name_fr: c.name_fr || "",
            nist: c.ids && c.ids.NIST ? c.ids.NIST : "",
            unit_nist: c.unit_nist || "",
            is_deprecated: Boolean(c.is_deprecated),
            groups: (c.groups || []).map((g) => g.slug),
            current: c.current
                ? {
                      value: c.current.value,
                      adjustment_role: c.current.adjustment_role,
                      role_label: c.current.role_label,
                      recommended_numeric_type: c.current.recommended_numeric_type,
                      value_source: c.current.value_source,
                  }
                : null,
        }));
        return JSON.stringify(slim).replace(/<\//g, "<\\/");
    });

    eleventyConfig.addFilter("taxonomyJson", (concepts) => {
        return JSON.stringify(concepts || []).replace(/<\//g, "<\\/");
    });

    eleventyConfig.addFilter("roleBadgeClass", (role) => {
        switch (role) {
            case "defining":
                return "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30";
            case "computed_exact":
                return "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30";
            case "adjusted":
                return "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30";
            case "computed_derived":
                return "bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border-indigo-500/30";
            default:
                return "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30";
        }
    });

    eleventyConfig.addFilter("storageBadgeClass", (storage) => {
        switch (storage) {
            case "float32":
                return "bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/30";
            case "float64":
                return "bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/30";
            default:
                return "bg-purple-500/15 text-purple-700 dark:text-purple-300 border-purple-500/30";
        }
    });

    eleventyConfig.addFilter("pct", (mapped, total) => {
        if (!total) return "0.0";
        return ((mapped / total) * 100).toFixed(1);
    });

    // Ordered narrative chapters collection
    eleventyConfig.addCollection("chapters", (collectionApi) => {
        return collectionApi
            .getFilteredByGlob("src/chapters/*.md")
            .sort((a, b) => (a.data.order || 0) - (b.data.order || 0));
    });

    return {
        pathPrefix: process.env.PATH_PREFIX !== undefined ? process.env.PATH_PREFIX : "/drum-constants/",
        dir: {
            input: "src",
            includes: "_includes",
            data: "_data",
            output: "_site",
        },
        templateFormats: ["md", "njk", "html"],
        markdownTemplateEngine: "njk",
        htmlTemplateEngine: "njk",
    };
};
