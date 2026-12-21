/*
 * Replaces every <select> with an in-page listbox.
 *
 * Chromium renders a native <select> popup as an OS-level window. On a bare
 * Xvfb display that popup is not reliably drawn into the framebuffer and cannot
 * be driven by synthetic mouse events, so a screenshot-based agent clicks the
 * control, sees nothing change, clicks where it believes the option is, and
 * loops forever. That is a property of our capture rig, not of the agent, and it
 * was silently capping task completion at zero on every form-heavy page.
 *
 * The original <select> is kept in the DOM (visually hidden but focusable) and
 * remains the source of truth: selecting an option writes through to it and
 * fires input/change, so existing page scripts and any code calling
 * select_option() keep working unchanged.
 */
(function () {
  "use strict";

  function enhance(sel) {
    if (sel.dataset.enhanced) return;
    sel.dataset.enhanced = "1";

    var wrap = document.createElement("div");
    wrap.className = "cs-wrap";

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cs-btn";
    btn.setAttribute("aria-haspopup", "listbox");
    btn.setAttribute("aria-expanded", "false");
    if (sel.id) btn.id = "cs_" + sel.id;

    var list = document.createElement("div");
    list.className = "cs-list";
    list.setAttribute("role", "listbox");
    list.hidden = true;

    function label() {
      var o = sel.options[sel.selectedIndex];
      return o ? o.textContent : "";
    }
    function sync() {
      btn.textContent = label();
      Array.prototype.forEach.call(list.children, function (item) {
        item.classList.toggle("sel", item.dataset.value === sel.value);
      });
    }

    Array.prototype.forEach.call(sel.options, function (opt, i) {
      var item = document.createElement("div");
      item.className = "cs-opt";
      item.setAttribute("role", "option");
      item.dataset.value = opt.value;
      item.textContent = opt.textContent;
      if (sel.id) item.id = "cs_" + sel.id + "_" + i;
      item.addEventListener("click", function (e) {
        e.stopPropagation();
        sel.value = opt.value;
        sel.dispatchEvent(new Event("input", { bubbles: true }));
        sel.dispatchEvent(new Event("change", { bubbles: true }));
        sync();
        close();
      });
      list.appendChild(item);
    });

    function open() {
      closeAll();
      list.hidden = false;
      btn.setAttribute("aria-expanded", "true");
      wrap.classList.add("open");
    }
    function close() {
      list.hidden = true;
      btn.setAttribute("aria-expanded", "false");
      wrap.classList.remove("open");
    }
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      if (list.hidden) open(); else close();
    });

    // Keep the select in the accessibility tree and in the tab order, but out of
    // the way visually — the visible control is the button.
    sel.classList.add("cs-native");
    sel.addEventListener("change", sync);

    sel.parentNode.insertBefore(wrap, sel);
    wrap.appendChild(btn);
    wrap.appendChild(list);
    wrap.appendChild(sel);
    sync();
  }

  function closeAll() {
    Array.prototype.forEach.call(document.querySelectorAll(".cs-wrap.open"),
      function (w) {
        w.classList.remove("open");
        w.querySelector(".cs-list").hidden = true;
        w.querySelector(".cs-btn").setAttribute("aria-expanded", "false");
      });
  }
  document.addEventListener("click", closeAll);

  function scan() {
    Array.prototype.forEach.call(document.querySelectorAll("select"), enhance);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", scan);
  } else {
    scan();
  }
  // Rows are added dynamically on the survey form.
  new MutationObserver(scan).observe(document.documentElement,
                                     { childList: true, subtree: true });
})();
