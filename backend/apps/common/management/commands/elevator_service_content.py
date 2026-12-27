"""Editorial copy for the elevator-inverter service page."""

import json
from pathlib import Path


_source = json.loads(
    Path(__file__).with_name("elevator_service_source.json").read_text(encoding="utf-8")
)
ELEVATOR_SERVICE_BODY_FA = _source["body_fa"]
ELEVATOR_SERVICE_BODY_EN = """
<h2>When should an elevator inverter be inspected?</h2>
<p>Unusual jolts at startup or stopping, recurring drive alarms, irregular movement or a drive that does not respond to commands are reasons to arrange an inspection. These symptoms can also come from the motor, encoder, brake, controller or wiring, so the fault should be diagnosed before replacing parts.</p>

<h2>What does elevator-drive repair include?</h2>
<p>The inspection is matched to the exact drive model and reported symptoms. Depending on the findings, it may include:</p>
<ul>
  <li>Checking power and control boards, the DC bus, power semiconductors and gate-drive circuits.</li>
  <li>Reviewing encoder feedback, drive commands and the brake interface alongside the elevator-control system.</li>
  <li>Checking the drive's recorded faults and operating parameters against the relevant model documentation.</li>
  <li>Repairing the affected circuit where practical, then testing the unit under suitable operating conditions.</li>
</ul>
<p>A fault code is a useful clue, not proof that the inverter is the only source of the problem.</p>

<h2>How the repair process works</h2>
<ol>
  <li><strong>Share the details:</strong> send the brand, model, fault code and a short description of when the symptom occurs.</li>
  <li><strong>Inspection and estimate:</strong> we assess the drive and explain the findings, expected cost and timing before repair.</li>
  <li><strong>Repair with approval:</strong> work starts only after you approve the estimate.</li>
  <li><strong>Testing and handover:</strong> the repaired drive is functionally tested; the test result and applicable service-warranty terms are explained at delivery.</li>
</ol>

<h2>What information should I send?</h2>
<ul>
  <li>Brand, exact model and a clear photo of the nameplate, if available.</li>
  <li>The displayed code and whether the issue occurs at startup, during travel or while stopping.</li>
  <li>Any recent changes to the drive, motor, encoder or elevator-control system that you know about.</li>
</ul>
<p>You do not need to open the control cabinet or change parameters to collect this information.</p>

<h2>Elevator safety comes first</h2>
<p>If the elevator moves irregularly, stops unexpectedly, or the drive has a burning smell or visible smoke, stop using it and contact the building's responsible elevator-maintenance provider. Do not open the drive or electrical cabinet; inspection should be carried out by a qualified technician.</p>

<h2>Repair cost and warranty</h2>
<p>Cost and timing depend on the model, the diagnosed fault and any required parts. ElectroGold shares an estimate before work begins and proceeds only after approval. Any applicable warranty conditions are explained with the estimate and at handover.</p>

<h2>Request an elevator-inverter inspection</h2>
<p>For advice, share the drive model and fault details through the repair-request form or call ElectroGold's technical team.</p>
""".strip()
