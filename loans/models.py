"""Unmanaged ORM mappings for the org-structure tables of the demo database.

Mazao demo: only the tables the sign-in and Power BI role mapping read
(regions, branches, roles, staff). Same definitions as the live ERP.
"""
from django.db import models


class Region(models.Model):
    region_id = models.IntegerField(primary_key=True)
    region_code = models.TextField()
    region_name = models.TextField()
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'regions'


class Branch(models.Model):
    branch_id = models.IntegerField(primary_key=True)
    branch_name = models.TextField()
    branch_code = models.TextField()
    region = models.ForeignKey(Region, models.DO_NOTHING, db_column='region_id', null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'branches'


class Role(models.Model):
    role_id = models.IntegerField(primary_key=True)
    role_name = models.TextField()
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'roles'


class Staff(models.Model):
    user_id = models.TextField(primary_key=True)
    branch = models.ForeignKey(Branch, models.DO_NOTHING, db_column='branch_id', null=True, blank=True)
    username = models.TextField()
    role = models.ForeignKey(Role, models.DO_NOTHING, db_column='role_id')
    full_name = models.TextField()
    is_active = models.BooleanField(null=True, blank=True)
    email = models.TextField(null=True, blank=True)
    reports_to = models.ForeignKey('self', models.DO_NOTHING, db_column='reports_to', null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'staff'
