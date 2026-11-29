/* Small, dependency-free tools. Each tool is a <section data-tool="..."> in the page. */
(function () {
  "use strict";

  function $(root, sel) { return root.querySelector(sel); }
  function fmtTime(totalMinutes) {
    var m = ((Math.round(totalMinutes) % 1440) + 1440) % 1440;
    var h = Math.floor(m / 60), mm = m % 60;
    var suffix = h >= 12 ? "PM" : "AM";
    var h12 = h % 12 === 0 ? 12 : h % 12;
    return h12 + ":" + (mm < 10 ? "0" : "") + mm + " " + suffix;
  }
  function fmtHours(mins) {
    var rounded = Math.ceil(mins);
    var h = Math.floor(rounded / 60), m = rounded % 60;
    var out = [];
    if (h) out.push(h + " hr");
    if (m) out.push(m + " min");
    return out.join(" ") || "0 min";
  }
  function fmtNum(n) { return Math.round(n).toLocaleString("en-US"); }
  function wholeNumber(input) {
    return input.validity.valid && Number.isInteger(input.valueAsNumber) ? input.valueAsNumber : NaN;
  }

  function dayTime(minutes) {
    var day = Math.floor(minutes / 1440);
    var label = day < 0 ? " (previous day)" : day > 0 ? " (next day)" : "";
    return fmtTime(minutes) + label;
  }

  /* ---------- Fasting window planner ---------- */
  function fastingPlanner(root) {
    var out = $(root, ".result");
    var form = $(root, "form");
    function run(e) {
      if (e) e.preventDefault();
      var mode = form.elements.mode.value;
      var t = form.elements.time.value;
      var fastH = parseInt(form.elements.fast.value, 10);
      if (!t) { out.innerHTML = '<span class="err">Enter a time first.</span>'; return; }
      var parts = t.split(":");
      var at = parseInt(parts[0], 10) * 60 + parseInt(parts[1], 10);
      var eatMin = (24 - fastH) * 60;
      var start, end;
      if (mode === "first") { start = at; end = at + eatMin; }
      else { end = at; start = at - eatMin; }
      out.innerHTML = "<p><strong>Eating window</strong> · " + dayTime(start) + " to " + dayTime(end) +
        " (" + fmtHours(eatMin) + ")</p><p><strong>Fasting window</strong> · " + dayTime(end) +
        " to " + dayTime(start + 1440) + " (" + fastH + " hours)</p>";
    }
    form.addEventListener("submit", run);
    form.addEventListener("input", run);
    run();
  }

  /* ---------- Step goal ramp planner ---------- */
  function stepGoal(root) {
    var out = $(root, ".result");
    var form = $(root, "form");
    function run(e) {
      if (e) e.preventDefault();
      var cur = wholeNumber(form.elements.current);
      var goal = wholeNumber(form.elements.goal);
      var inc = parseInt(form.elements.inc.value, 10);
      if (isNaN(cur) || isNaN(goal)) {
        out.innerHTML = '<span class="err">Enter a whole number from 0 to 40,000 for your average and from 1 to 40,000 for your target.</span>';
        return;
      }
      if (goal <= cur) {
        out.innerHTML = "<p><strong>You already average at least " + fmtNum(goal) + " steps a day.</strong> " +
          "You could keep this level, or choose a higher target.</p>";
        return;
      }
      var weeks = Math.ceil((goal - cur) / inc);
      var rows = "";
      var shown = Math.min(weeks, 26);
      for (var w = 1; w <= shown; w++) {
        var v = Math.min(cur + inc * w, goal);
        rows += '<tr><th scope="row">Week ' + w + "</th><td>" + fmtNum(v) + " steps a day</td></tr>";
      }
      var more = weeks > 26 ? "<p class=\"meta\">Showing the first 26 weeks of " + weeks + ".</p>" : "";
      out.innerHTML = "<p><strong>About " + weeks + " week" + (weeks === 1 ? "" : "s") + " to reach " + fmtNum(goal) +
        " steps a day</strong> at +" + fmtNum(inc) + " steps a day each week.</p>" +
        '<div class="tablewrap"><table><thead><tr><th scope="col">When</th><th scope="col">Daily step target</th></tr></thead><tbody>' + rows +
        "</tbody></table></div>" + more;
    }
    form.addEventListener("submit", run);
    form.addEventListener("input", run);
    run();
  }

  /* ---------- Weekly walking minutes ---------- */
  function walkingMinutes(root) {
    var out = $(root, ".result");
    var form = $(root, "form");
    function run(e) {
      if (e) e.preventDefault();
      var days = wholeNumber(form.elements.days);
      var minutes = wholeNumber(form.elements.minutes);
      if (isNaN(days) || isNaN(minutes)) {
        out.innerHTML = '<span class="err">Enter 1 to 7 days and 1 to 1,440 whole minutes per walking day.</span>';
        return;
      }
      out.innerHTML = "<p><strong>" + fmtNum(days * minutes) + " minutes per week</strong> · " + minutes +
        " minutes × " + days + (days === 1 ? " walking day" : " walking days") + ".</p>";
    }
    form.addEventListener("submit", run);
    form.addEventListener("input", run);
    run();
  }

  /* ---------- Step gap walking estimate ---------- */
  function stepGap(root) {
    var out = $(root, ".result");
    var form = $(root, "form");
    var perMin = parseFloat(root.getAttribute("data-walk-steps-per-min"));
    function run(e) {
      if (e) e.preventDefault();
      var goal = wholeNumber(form.elements.goal);
      var steps = wholeNumber(form.elements.steps);
      if (isNaN(goal) || isNaN(steps)) {
        out.innerHTML = '<span class="err">Enter a whole number from 1 to 40,000 for your goal and from 0 to 40,000 for today\'s steps.</span>';
        return;
      }
      var gap = goal - steps;
      if (gap <= 0) {
        out.innerHTML = "<p><strong>You're at or above your goal.</strong> Nothing to make up today.</p>";
        return;
      }
      var walkMin = gap / perMin;
      var duration = walkMin < 1 ? "less than a minute" : "about " + fmtHours(walkMin);
      out.innerHTML = "<p><strong>You're " + fmtNum(gap) + " steps short.</strong> That's " + duration +
        " of walking at " + fmtNum(perMin) + " steps per minute.</p>";
    }
    form.addEventListener("submit", run);
    form.addEventListener("input", run);
    run();
  }

  var tools = { "fasting-planner": fastingPlanner, "step-goal": stepGoal, "walking-minutes": walkingMinutes, "step-gap": stepGap };
  document.querySelectorAll("[data-tool]").forEach(function (el) {
    var fn = tools[el.getAttribute("data-tool")];
    if (fn) fn(el);
  });

  /* Track App Store outbound clicks separately from Google Search clicks. */
  document.addEventListener("click", function (event) {
    var link = event.target.closest('a[href*="apps.apple.com/"]');
    if (!link || typeof window.gtag !== "function") return;
    var destination;
    try { destination = new URL(link.href); } catch (_) { return; }
    window.gtag("event", "app_store_click", {
      link_url: destination.href,
      app_store_ct: destination.searchParams.get("ct") || "",
      page_path: window.location.pathname
    });
  });
})();

