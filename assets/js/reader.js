/* Enhance the static reference. Plain headings, links and SVGs work without JS. */
(function () {
  "use strict";

  function button(label, action) {
    const control = document.createElement("button");
    control.type = "button";
    control.textContent = label;
    control.addEventListener("click", action);
    return control;
  }

  function copyButton(label, value, id) {
    let timer;
    const control = button(label, async function () {
      try {
        await navigator.clipboard.writeText(value);
        control.textContent = "Copied";
        clearTimeout(timer);
        timer = setTimeout(() => { control.textContent = label; }, 1800);
      } catch {
        // Clipboard access may be disabled in an embedded or offline preview.
        window.prompt(label + " for " + id, value);
      }
    });
    control.setAttribute("aria-label", label + " for " + id);
    return control;
  }

  document.querySelectorAll("section.rule").forEach(function (rule) {
    const id = rule.dataset.rule;
    const heading = rule.querySelector("h3");
    const number = document.createElement("span");
    number.className = "rule-number";
    // Keep the original text, punctuation and generated heading fragment.
    const first = heading.firstChild;
    if (first.nodeType === Node.TEXT_NODE && first.data.startsWith(id + ":")) {
      first.splitText(id.length + 1);
      number.append(first);
      heading.prepend(number);
    }
    rule.setAttribute("aria-labelledby", heading.id);

    const actions = document.createElement("div");
    actions.className = "actions";
    actions.setAttribute("aria-live", "polite");
    const url = new URL(location.href);
    url.search = "";
    url.hash = rule.querySelector("a[id]").id;
    actions.append(copyButton("Copy link", url.href, id), copyButton("Copy ID", id, id));
    heading.after(actions);
  });

  function showDiagram(link) {
    const dialog = document.createElement("dialog");
    dialog.className = "reader-dialog";
    dialog.setAttribute("aria-label", "Diagram viewer");
    const tools = document.createElement("header");
    const viewport = document.createElement("div");
    viewport.tabIndex = 0;
    viewport.setAttribute("aria-label", "Diagram. Use arrow keys to pan.");
    const image = new Image();
    image.alt = link.querySelector("img")?.alt || link.closest("li")?.textContent || "Review profile";
    image.src = link.href;
    let zoom = 100;
    function resize(percent) {
      zoom = Math.max(100, Math.min(800, percent));
      image.style.width = zoom + "%";
      reset.textContent = zoom + "%";
    }
    const reset = button("100%", () => resize(100));
    reset.title = "Fit to width";
    const smaller = button("−", () => resize(zoom / 2));
    const larger = button("+", () => resize(zoom * 2));
    smaller.setAttribute("aria-label", "Zoom out");
    larger.setAttribute("aria-label", "Zoom in");
    tools.append(smaller, reset, larger, button("Close", () => dialog.close()));
    viewport.append(image);
    dialog.append(tools, viewport);
    document.body.append(dialog);
    dialog.addEventListener("close", () => dialog.remove());
    dialog.showModal();
    resize(100);
  }

  if (typeof HTMLDialogElement !== "undefined") {
    document.querySelectorAll('main a[href$=".svg"]').forEach(function (link) {
      function open(event) {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        showDiagram(link);
      }
      link.addEventListener("click", open);
      const image = link.querySelector("img");
      if (!image) return;
      const paragraph = link.closest("p");
      const source = paragraph.nextElementSibling?.querySelector('a[href$=".sacm.xmi"]');
      const figure = document.createElement("figure");
      const caption = document.createElement("figcaption");
      const title = document.createElement("strong");
      title.textContent = image.alt;
      title.setAttribute("aria-hidden", "true");
      caption.append(title);
      const enlarge = document.createElement("a");
      enlarge.href = link.getAttribute("href");
      enlarge.textContent = "View full size";
      enlarge.addEventListener("click", open);
      caption.className = "figure-tools";
      caption.append(enlarge);
      if (source && source.parentElement.tagName === "P" &&
          source.parentElement.textContent.trim() === source.textContent.trim()) {
        const parent = source.parentElement;
        source.textContent = "Download SACM XMI";
        source.setAttribute("download", "");
        caption.append(source);
        parent.remove();
      }
      paragraph.replaceWith(figure);
      figure.append(link, caption);
    });
  }

  if (typeof ResizeObserver !== "undefined") {
    const observer = new ResizeObserver(function (entries) {
      entries.forEach(function (entry) {
        const table = entry.target;
        const wide = table.scrollWidth > table.clientWidth + 1;
        table.previousElementSibling.hidden = !wide;
        table.tabIndex = wide ? 0 : -1;
      });
    });
    document.querySelectorAll("main table").forEach(function (table) {
      const hint = document.createElement("span");
      hint.className = "table-hint";
      hint.textContent = "Scroll sideways for more columns →";
      hint.hidden = true;
      table.before(hint);
      observer.observe(table);
    });
  }
})();
