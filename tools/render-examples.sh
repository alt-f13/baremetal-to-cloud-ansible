#!/usr/bin/env bash
# Regenerate examples/ from the example inventory, offline:
# kickstart file, hardware report and LLDP graph from recorded fixtures,
# and the Arista fabric (configs + docs) built by AVD.
# CI runs this and fails if the committed examples differ.
set -euo pipefail
cd "$(dirname "$0")/.."

ansible-playbook tests/render.yml
ansible-playbook playbooks/60_fabric_arista.yml --tags build

rm -rf examples/fabric
mkdir -p examples/fabric/configs examples/fabric/docs
cp inventory/example/intended/configs/*.cfg examples/fabric/configs/
cp inventory/example/documentation/fabric/*.md examples/fabric/docs/
cp inventory/example/documentation/devices/*.md examples/fabric/docs/
