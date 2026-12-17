// Builds the search prompt in the browser. Same rules as pipeline/prompts.py:
// scripts/check_prompts.py checks that both give the same text.
"use strict";
const PromptKit = (() => {
  const START = "\u0001", END = "\u0002";        // surround the parts that depend on the field
  const block = name => new RegExp(`(<!-- field:${name} -->\\n)[^]*?(<!-- /field:${name} -->\\n?)`, "g");

  function fillBlock(text, field, data) {
    const lists = { topics: field.topics, keywords: field.keywords, searches: field.keywords.slice(0, data.max_searches) };
    for (const [key, fallback] of Object.entries(data.defaults)) lists[key] = field[key]?.length ? field[key] : fallback;
    return text.split("\n").flatMap(line => {
      line = line.replaceAll("{{name}}", () => field.name.trim());
      for (const [key, items] of Object.entries(lists)) line = line.replaceAll(`{{${key}}}`, () => items.join(", "));
      const repeat = line.match(/\{\{(\w+)\*\}\}/);
      return repeat ? lists[repeat[1]].map((item, i) => line.replaceAll("{{n}}", i + 1).replaceAll(repeat[0], () => item)) : [line];
    }).join("\n");
  }

  function institute(region, uni, field) {
    const hint = field.default ? region.institute_hint : region.field_hint.replaceAll("{field}", () => field.name.trim());
    return (field.default && uni.institute) || hint.replaceAll("{university}", () => uni.university).replaceAll("{short}", () => uni.short);
  }

  // Returns the prompt with START and END around the field's parts; plain() removes them.
  function build(data, { region: key, uni, field, chat, date }) {
    const region = data.regions[key];
    let text = region.prompt;
    const put = (name, body) => { text = text.replace(block(name), (_, open, close) => open + body + close); };
    if (!field.default) for (const [name, body] of Object.entries(data.template)) if (name !== "chat") put(name, fillBlock(body, field, data));
    if (chat) put("output", fillBlock(data.template.chat, field, data));
    text = text.replace(/<!-- (\/?)field:(\w+) -->\n?/g, (_, close, name) => name === "output" ? "" : close ? END : START);

    const rows = [["TARGET_UNIVERSITY", uni.university], ["TARGET_UNIVERSITY_FULL_ADDRESS", uni.address], ["UNIVERSITY_DOMAIN", uni.domain],
      ["UNIVERSITY_SHORT_NAME", uni.short], ["REGIONAL_AI_INSTITUTE", institute(region, uni, field)]];
    const width = Math.max(...rows.map(r => r[0].length)), rule = "=".repeat(64);
    const config = [rule, "TARGET CONFIGURATION (filled in for this run)", rule, ...rows.map(([k, v]) => `${k.padEnd(width)} : ${v}`), rule].join("\n");
    text = text.replace(/┌[^]*?┘/, () => config);
    for (const [name, value] of [...rows, ["CURRENT_DATE", date]]) text = text.replaceAll(`[${name}]`, () => value);
    return text;
  }

  return { START, END, build, plain: text => text.replace(/[\u0001\u0002]/g, "") };
})();
if (typeof module !== "undefined") module.exports = PromptKit;
