#!/bin/bash
# Installiert alle Werkzeuge für den 3d-druck-meister (frei lizenziert).
pip install -q build123d trimesh numpy-stl manifold3d shapely pillow svgpathtools google-genai
echo "Fertig. Slicer (OrcaSlicer) installiert der Skill print3d bei Bedarf."
