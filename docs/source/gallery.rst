Examples and gallery
====================

Measured compression
--------------------

.. figure:: ../../examples/results/compression.gif
   :alt: Animated JPEG quality and size tradeoff over 60 measured budgets
   :width: 100%

   A deterministic pastel texture is compressed with 60 distinct byte limits. The panels compare decoded output, absolute pixel error, actual encoded bytes, quality and megapixels. Every JPEG output satisfies its specified limit.

.. code-block:: bash

   pip install -e ".[examples]"
   python examples/render_gallery.py

The example writes the measured results to samples in compression.csv next to the gallery.
