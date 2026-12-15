"""
Reporting bounded context.

Deliberately has no models. Reporting reads from Appointments and Queue
and never changes them (SRS section 5, C4 Level 3). A reporting bug must
not be able to corrupt the queue.

Aggregation lives in reporting/services.py and uses the other contexts'
published querysets, not their tables directly.
"""
