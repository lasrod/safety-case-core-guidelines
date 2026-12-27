/* Sidebar navigation behaviour for the SCCG site.
 * Markup comes from _includes/sccg-nav.html; everything here is progressive
 * enhancement, so the nav stays a usable link list without JavaScript. */
(function () {
  "use strict";

  var nav = document.getElementById("sccg-nav");
  if (!nav) {
    return;
  }

  var layout = nav.parentNode;
  var filterInput = document.getElementById("sccg-nav-filter");
  var noMatch = document.getElementById("sccg-nav-no-match");
  var categories = Array.prototype.slice.call(nav.querySelectorAll(".sccg-nav-category"));
  /* One query decides the layout. The stylesheet uses its exact complement,
   * `not all and (min-width: 62em)`, so no width falls between the two. */
  var wide = window.matchMedia
    ? window.matchMedia("(min-width: 62em)")
    : { matches: true };
  var STORAGE_KEY = "sccg-nav-open";

  function isNarrow() {
    return !wide.matches;
  }

  /* ---- stored open/closed state per category --------------------------- */

  function readStoredState() {
    try {
      return JSON.parse(window.localStorage.getItem(STORAGE_KEY)) || {};
    } catch (error) {
      return {};
    }
  }

  function writeStoredState(state) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (error) {
      /* private mode or blocked storage: keep the default open state */
    }
  }

  var storedState = readStoredState();
  categories.forEach(function (details) {
    var id = details.getAttribute("data-category");
    if (Object.prototype.hasOwnProperty.call(storedState, id)) {
      details.open = Boolean(storedState[id]);
    }
    details.addEventListener("toggle", function () {
      if (nav.classList.contains("is-filtering")) {
        return;
      }
      var state = readStoredState();
      state[id] = details.open;
      writeStoredState(state);
    });
  });

  /* ---- link targets on this page --------------------------------------- */

  function safeDecode(value) {
    try {
      return decodeURIComponent(value);
    } catch (error) {
      /* malformed percent-encoding: no anchor can match it anyway */
      return value;
    }
  }

  function targetFor(link) {
    var href = link.getAttribute("href") || "";
    var hashIndex = href.indexOf("#");
    if (hashIndex < 0) {
      return null;
    }
    var id = safeDecode(href.slice(hashIndex + 1));
    if (!id) {
      return null;
    }
    return document.getElementById(id);
  }

  function inDocumentOrder(a, b) {
    var relation = a.target.compareDocumentPosition(b.target);
    if (relation & Node.DOCUMENT_POSITION_FOLLOWING) {
      return -1;
    }
    if (relation & Node.DOCUMENT_POSITION_PRECEDING) {
      return 1;
    }
    return 0;
  }

  var navLinks = Array.prototype.slice.call(nav.querySelectorAll("a[href*='#']"));
  var spyTargets = [];

  navLinks.forEach(function (link) {
    var target = targetFor(link);
    if (!target) {
      return;
    }
    spyTargets.push({ link: link, target: target });
  });

  spyTargets.sort(inDocumentOrder);

  /* ---- accept "#CL.4" style hashes pasted from tool output ------------- */

  function normalizeHash() {
    var raw = window.location.hash;
    if (!raw || raw.length < 2) {
      return;
    }
    var id = safeDecode(raw.slice(1)).trim();
    if (document.getElementById(id)) {
      return;
    }
    var match = /^([A-Za-z]{2})[.\-_ ]?(\d+)$/.exec(id);
    if (!match) {
      return;
    }
    var canonical = (match[1] + match[2]).toLowerCase();
    if (document.getElementById(canonical)) {
      window.location.replace("#" + canonical);
    }
  }

  normalizeHash();
  window.addEventListener("hashchange", normalizeHash);

  /* ---- "On this page" for pages without generated section data --------- */

  var pageSections = document.getElementById("sccg-page-sections");
  var main = document.getElementById("content");
  if (pageSections && main) {
    var headings = Array.prototype.slice.call(main.querySelectorAll('h2[id], h3[id$="-review"], #data-package-fields, #review-results'));
    if (headings.length) {
      var groupHeading = document.createElement("p");
      groupHeading.className = "sccg-nav-heading";
      groupHeading.textContent = "On this page";
      var list = document.createElement("ul");
      list.className = "sccg-nav-list sccg-nav-sections";
      headings.forEach(function (element) {
        var item = document.createElement("li");
        var link = document.createElement("a");
        link.href = "#" + element.id;
        link.textContent = element.textContent;
        item.appendChild(link);
        list.appendChild(item);
        spyTargets.push({ link: link, target: element });
      });
      pageSections.appendChild(groupHeading);
      pageSections.appendChild(list);
      spyTargets.sort(inDocumentOrder);
    }
  }

  /* ---- narrow screens: the sidebar becomes a drawer behind a toggle ---- */

  /* The drawer is pinned to the viewport rather than opened in the page
   * flow: opened in the flow, it appeared at the top of the layout, above a
   * reader who had scrolled down, and the toggle looked dead. */

  var toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "sccg-nav-toggle";
  toggle.setAttribute("aria-controls", "sccg-nav");
  toggle.textContent = "☰  SCCG navigation";
  layout.insertBefore(toggle, nav);

  var backdrop = document.createElement("div");
  backdrop.className = "sccg-nav-backdrop";
  backdrop.hidden = true;
  layout.insertBefore(backdrop, nav);

  var closeButton = document.createElement("button");
  closeButton.type = "button";
  closeButton.className = "sccg-nav-close";
  closeButton.setAttribute("aria-label", "Close SCCG navigation");
  closeButton.textContent = "✕  Close";
  var closeHost = nav.querySelector(".sccg-nav-search") || nav.querySelector(".sccg-nav-inner") || nav;
  closeHost.insertBefore(closeButton, closeHost.firstChild);

  /* Without this class the stylesheet leaves the nav as a plain link list. */
  layout.classList.add("is-enhanced");

  /* Everything outside the drawer's own branch of the page: the siblings of
   * the nav and of each of its ancestors, up to the body. */
  function backgroundElements() {
    var elements = [];
    var node = nav;
    while (node && node !== document.body && node.parentNode) {
      Array.prototype.forEach.call(node.parentNode.children, function (sibling) {
        if (sibling !== node && sibling !== backdrop && sibling.tagName !== "SCRIPT") {
          elements.push(sibling);
        }
      });
      node = node.parentNode;
    }
    return elements;
  }

  function setNavVisible(visible) {
    var drawerOpen = visible && isNarrow();
    nav.hidden = !visible;
    toggle.setAttribute("aria-expanded", visible ? "true" : "false");
    backdrop.hidden = !drawerOpen;
    document.documentElement.classList.toggle("sccg-nav-locked", drawerOpen);
    /* While the drawer is open the page behind it is inert, so keyboard and
     * assistive-technology users stay inside the drawer. */
    backgroundElements().forEach(function (element) {
      element.toggleAttribute("inert", drawerOpen);
    });
  }

  function openDrawer() {
    setNavVisible(true);
    if (activeLink) {
      keepInView(activeLink);
    }
    closeButton.focus();
  }

  function closeDrawer(returnFocus) {
    setNavVisible(false);
    if (returnFocus) {
      toggle.focus();
    }
  }

  function applyBreakpoint() {
    setNavVisible(!isNarrow());
  }

  toggle.addEventListener("click", function () {
    if (nav.hidden) {
      openDrawer();
    } else {
      closeDrawer(false);
    }
  });
  closeButton.addEventListener("click", function () {
    closeDrawer(true);
  });
  backdrop.addEventListener("click", function () {
    closeDrawer(true);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && isNarrow() && !nav.hidden) {
      closeDrawer(true);
    }
  });

  if (typeof wide.addEventListener === "function") {
    wide.addEventListener("change", applyBreakpoint);
  } else if (typeof wide.addListener === "function") {
    wide.addListener(applyBreakpoint);
  }
  applyBreakpoint();

  nav.addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a") : null;
    if (link && filterInput && filterInput.value) {
      filterInput.value = "";
      clearFilter();
    }
    if (link && isNarrow()) {
      closeDrawer(false);
      /* The link is now hidden, so focus cannot stay on it. Move focus to
       * the destination; the link's default action then scrolls there. */
      var target = targetFor(link);
      if (target) {
        if (!target.hasAttribute("tabindex")) {
          target.setAttribute("tabindex", "-1");
        }
        target.focus({ preventScroll: true });
      }
    }
  });

  /* ---- filter ---------------------------------------------------------- */

  var ruleLinks = Array.prototype.slice.call(nav.querySelectorAll(".sccg-nav-rules a"));
  var sectionItems = Array.prototype.slice.call(nav.querySelectorAll(".sccg-nav-sections li"));

  ruleLinks.forEach(function (link) {
    var id = (link.getAttribute("data-rule-id") || "").toLowerCase();
    var title = link.textContent.toLowerCase();
    link.setAttribute("data-search", id + " " + id.replace(/\./g, "") + " " + title);
  });

  function clearFilter() {
    nav.classList.remove("is-filtering");
    ruleLinks.forEach(function (link) {
      link.parentNode.hidden = false;
    });
    sectionItems.forEach(function (item) {
      item.hidden = false;
    });
    var state = readStoredState();
    categories.forEach(function (details) {
      details.hidden = false;
      var id = details.getAttribute("data-category");
      details.open = Object.prototype.hasOwnProperty.call(state, id) ? Boolean(state[id]) : true;
    });
    if (noMatch) {
      noMatch.hidden = true;
    }
  }

  function applyFilter(rawQuery) {
    var query = rawQuery.trim().toLowerCase();
    if (!query) {
      clearFilter();
      return;
    }
    nav.classList.add("is-filtering");
    var compact = query.replace(/[\s.]/g, "");
    var matches = 0;
    categories.forEach(function (details) {
      var categoryMatches = 0;
      var links = Array.prototype.slice.call(details.querySelectorAll(".sccg-nav-rules a"));
      links.forEach(function (link) {
        var haystack = link.getAttribute("data-search") || "";
        var hit = haystack.indexOf(query) >= 0 || haystack.indexOf(compact) >= 0;
        link.parentNode.hidden = !hit;
        if (hit) {
          categoryMatches += 1;
        }
      });
      details.hidden = categoryMatches === 0;
      details.open = categoryMatches > 0;
      matches += categoryMatches;
    });
    sectionItems.forEach(function (item) {
      var hit = item.textContent.toLowerCase().indexOf(query) >= 0;
      item.hidden = !hit;
      if (hit) {
        matches += 1;
      }
    });
    if (noMatch) {
      noMatch.hidden = matches > 0;
    }
  }

  if (filterInput) {
    filterInput.addEventListener("input", function () {
      applyFilter(filterInput.value);
    });

    filterInput.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        /* First Escape clears the filter; with nothing to clear, it
         * reaches the document and closes the drawer. */
        if (filterInput.value) {
          event.stopPropagation();
          filterInput.value = "";
          clearFilter();
        }
        return;
      }
      if (event.key !== "Enter") {
        return;
      }
      event.preventDefault();
      var first = ruleLinks.filter(function (link) {
        var category = link.closest(".sccg-nav-category");
        return !link.parentNode.hidden && !(category && category.hidden);
      })[0];
      if (first) {
        first.click();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (document.querySelector("dialog[open]") || event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) {
        return;
      }
      var active = document.activeElement;
      var tag = active ? active.tagName : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || (active && active.isContentEditable)) {
        return;
      }
      event.preventDefault();
      if (isNarrow()) {
        setNavVisible(true);
      }
      filterInput.focus();
      filterInput.select();
    });
  }

  /* ---- highlight the section currently in view ------------------------- */

  var activeLink = null;
  var queued = false;
  var brandTitle = document.querySelector(".brand-title");
  var masthead = document.querySelector(".masthead");
  var defaultTitle = brandTitle.textContent;
  var defaultToggle = toggle.textContent;
  toggle.setAttribute("aria-label", "Open SCCG navigation");

  function showReadingPosition(target) {
    var rule = target.closest(".rule");
    var label = "";
    if (rule) {
      var heading = rule.querySelector("h3");
      var edge = isNarrow() ? toggle.getBoundingClientRect().bottom :
        masthead.getBoundingClientRect().bottom;
      if (heading.getBoundingClientRect().bottom <= edge && rule.getBoundingClientRect().bottom > edge) {
        label = heading.textContent;
      }
    }
    var title = label || defaultTitle;
    if (brandTitle.textContent !== title) {
      brandTitle.textContent = title;
      toggle.textContent = label ? "☰  " + label : defaultToggle;
    }
  }

  if (!spyTargets.length) {
    return;
  }

  function keepInView(link) {
    if (nav.hidden || nav.scrollHeight <= nav.clientHeight) {
      return;
    }
    var linkTop = link.offsetTop;
    var linkBottom = linkTop + link.offsetHeight;
    if (linkTop < nav.scrollTop + 40) {
      nav.scrollTop = Math.max(0, linkTop - 80);
    } else if (linkBottom > nav.scrollTop + nav.clientHeight - 20) {
      nav.scrollTop = linkBottom - nav.clientHeight + 60;
    }
  }

  function updateActive() {
    queued = false;
    var current = spyTargets[0];
    var threshold = (isNarrow() ? toggle : masthead).getBoundingClientRect().bottom + 20;
    for (var index = 0; index < spyTargets.length; index += 1) {
      if (spyTargets[index].target.getBoundingClientRect().top <= threshold) {
        current = spyTargets[index];
      } else {
        break;
      }
    }
    showReadingPosition(current.target);
    if (current.link === activeLink) {
      return;
    }
    if (activeLink) {
      activeLink.classList.remove("is-active");
      activeLink.removeAttribute("aria-current");
    }
    activeLink = current.link;
    activeLink.classList.add("is-active");
    activeLink.setAttribute("aria-current", "location");
    var category = activeLink.closest("details");
    if (category && !nav.classList.contains("is-filtering")) category.open = true;
    keepInView(activeLink);
  }

  function requestUpdate() {
    if (queued) {
      return;
    }
    queued = true;
    window.requestAnimationFrame(updateActive);
  }

  window.addEventListener("scroll", requestUpdate, { passive: true });
  window.addEventListener("resize", requestUpdate);
  requestUpdate();
})();
