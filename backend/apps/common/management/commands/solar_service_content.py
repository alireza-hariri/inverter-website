"""Editorial copy for the solar-plant and inverter service page."""

import json
from pathlib import Path


_source = json.loads(
    Path(__file__).with_name("solar_service_source.json").read_text(encoding="utf-8")
)
SOLAR_SERVICE_BODY_FA = _source["body_fa"]
SOLAR_SERVICE_BODY_EN = """
<h2>When does a solar inverter need an inspection?</h2>
<p>Recurring alarms, unexpected shutdowns, failure to connect to the grid, low or interrupted production, or a monitoring connection that has stopped reporting can be reasons to investigate. The cause may be the inverter, the PV array, cabling, grid conditions or communications, so production loss alone does not identify a failed part.</p>

<h2>What is included in solar-inverter diagnostics?</h2>
<p>We first identify the exact model and whether the unit is grid-tied, hybrid or off-grid. Depending on the equipment and symptoms, inspection may include:</p>
<ul>
  <li>Reviewing recorded alarms, operating data and MPPT behavior.</li>
  <li>Checking the inverter's DC input, AC output, power and control sections, and internal protection circuits.</li>
  <li>Investigating monitoring or communication faults and settings relevant to the model and installation.</li>
  <li>Functional testing after repair using conditions appropriate to the inverter and test setup.</li>
</ul>
<p>Panels, shading, connectors, installation design and grid quality can also affect output. We explain when the evidence points outside the inverter itself.</p>

<h2>How the repair request is handled</h2>
<ol>
  <li><strong>Share the model and alert:</strong> send the nameplate details, displayed code and when it occurs.</li>
  <li><strong>Initial assessment:</strong> we review the information and inspect the unit as needed.</li>
  <li><strong>Estimate and approval:</strong> findings, expected cost and timing are provided before repair begins.</li>
  <li><strong>Repair and test:</strong> the relevant circuit is addressed where practical, then the inverter is functionally checked and the result explained at handover.</li>
</ol>

<h2>What information is useful?</h2>
<ul>
  <li>Brand, full model and whether the system is grid-tied, hybrid or off-grid.</li>
  <li>Fault code, alert screenshot or monitoring report, if available.</li>
  <li>When the fault began and whether it follows a grid event, weather change or other known condition.</li>
</ul>
<p>Do not send monitoring passwords or account login details. The model and fault information are enough to start the discussion.</p>

<h2>Solar electrical safety</h2>
<p>PV cables can remain hazardous in daylight, and stored energy may remain inside equipment after shutdown. Do not open the inverter, disconnect PV wiring or take measurements yourself. Inspection should be performed by a qualified solar-electrical technician following the manufacturer's instructions and site safety procedures.</p>

<h2>Repair cost and system performance</h2>
<p>Repair cost depends on the model, diagnosed fault and any required parts. We provide an estimate before starting work. Repairing an inverter does not by itself guarantee a particular plant yield: panel condition, orientation, shading, cabling and grid conditions also affect production.</p>

<h2>Request a solar-inverter assessment</h2>
<p>Send the exact model and fault details through the repair-request form or call ElectroGold to discuss the next step.</p>
""".strip()
