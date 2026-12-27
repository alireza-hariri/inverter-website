"""Editorial copy for the industrial-drive service page."""

import json
from pathlib import Path


_source = json.loads(
    Path(__file__).with_name("industrial_service_source.json").read_text(encoding="utf-8")
)
INDUSTRIAL_SERVICE_BODY_FA = _source["body_fa"]
INDUSTRIAL_SERVICE_BODY_EN = """
<h2>When should an industrial drive be inspected?</h2>
<p>Recurring alarms, unexpected trips, unstable speed or torque, overheating, communication loss or a drive that will not start can all justify a technical inspection. Similar symptoms may also involve the motor, load, supply, cabling or control system; the drive should not be blamed or replaced on the alarm code alone.</p>

<h2>What is checked during industrial VFD repair?</h2>
<p>The inspection starts with the model, fault history and operating conditions. Based on the equipment, it may cover:</p>
<ul>
  <li><strong>Power stage:</strong> rectifier, DC-bus capacitors and IGBT/IPM devices.</li>
  <li><strong>Control and supplies:</strong> control boards, gate-drive circuits and switching power supplies.</li>
  <li><strong>Protection and operation:</strong> current, voltage and temperature-related trips, plus the way the drive behaves with its motor and load.</li>
  <li><strong>Communications:</strong> control wiring and the configured fieldbus or industrial-network connection, where applicable.</li>
</ul>
<p>Parameter changes are considered only after identifying the exact drive and application; settings should not be copied from a different model or installation.</p>

<h2>From inspection to return</h2>
<ol>
  <li><strong>Send the basics:</strong> brand, model, nameplate rating, alarm code and a brief description of the process and fault conditions.</li>
  <li><strong>Technical assessment:</strong> we inspect the unit and explain what the evidence does—and does not—show.</li>
  <li><strong>Approve the estimate:</strong> expected cost and timing are shared before repair; no work starts without your approval.</li>
  <li><strong>Repair and test:</strong> the unit is repaired where practical and functionally tested under conditions appropriate to its model and available test setup.</li>
</ol>

<h2>What should I prepare before contacting us?</h2>
<ul>
  <li>Exact model and power rating from the nameplate.</li>
  <li>Fault code, when it appears, and whether it follows startup, a speed change or a change in load.</li>
  <li>Motor details and any recent wiring, process or parameter changes, if known.</li>
</ul>
<p>Do not open the drive or take electrical measurements unless you are qualified and following your site's safety procedures.</p>

<h2>Electrical and production safety</h2>
<p>Industrial drives can retain hazardous voltage after power is removed. Isolation and inspection must follow the site's approved safety procedure and be handled by authorized personnel. If a machine behaves unpredictably, use the responsible site's shutdown and maintenance process rather than repeatedly resetting the drive.</p>

<h2>Cost, timing and service terms</h2>
<p>The estimate depends on the drive model, fault, parts availability and required testing. We explain the findings and expected cost before repair. Any service-warranty conditions are clarified with the estimate and at handover.</p>

<h2>Discuss an industrial-drive fault</h2>
<p>Send the model and alarm details through the repair-request form or call ElectroGold for an initial discussion about the next step.</p>
""".strip()
