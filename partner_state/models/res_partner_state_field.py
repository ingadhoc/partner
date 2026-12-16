##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################

from odoo import api, fields, models
from odoo.exceptions import ValidationError

# field types that mail.tracking.value can store
TRACKABLE_TYPES = {
    "boolean",
    "char",
    "date",
    "datetime",
    "float",
    "integer",
    "many2many",
    "many2one",
    "monetary",
    "one2many",
    "selection",
    "text",
}


class ResPartnerStateField(models.Model):
    _name = "res.partner.state_field"
    _description = "Partner State Fields"

    field_id = fields.Many2one(
        "ir.model.fields",
        string="Field",
        required=True,
        domain=[("model_id.model", "=", "res.partner")],
        ondelete="cascade",
    )
    approval = fields.Boolean("Approval?", help="Required for Approval", default=True)
    changes = fields.Boolean("Changes?", help="Track changes of the partner in the chatter box")
    native_tracking = fields.Boolean(compute="_compute_native_tracking")
    tracking_supported = fields.Boolean(compute="_compute_tracking_supported")
    chatter_tracking = fields.Boolean(
        compute="_compute_chatter_tracking",
        inverse="_inverse_chatter_tracking",
        help="Fields with native tracking are always tracked.",
    )
    track = fields.Boolean("Track?", help="Track and, if change, go back to Potencial", default=True)
    block_edition = fields.Boolean(
        help="Do not allow to edit this field if the partner is approved",
        default=True,
    )

    @api.depends("field_id.tracking")
    def _compute_native_tracking(self):
        for line in self:
            line.native_tracking = bool(line.field_id.tracking)

    @api.depends("field_id.ttype")
    def _compute_tracking_supported(self):
        for line in self:
            line.tracking_supported = line.field_id.ttype in TRACKABLE_TYPES

    @api.depends("changes", "native_tracking", "tracking_supported")
    def _compute_chatter_tracking(self):
        for line in self:
            line.chatter_tracking = (line.changes and line.tracking_supported) or line.native_tracking

    def _inverse_chatter_tracking(self):
        for line in self.filtered(lambda x: not x.native_tracking):
            line.changes = line.chatter_tracking

    @api.onchange("track", "field_id")
    def _compute_changes(self):
        if not self.tracking_supported:
            self.changes = False
        elif self.track:
            self.changes = True

    @api.constrains("changes", "field_id")
    def _check_changes_tracking_supported(self):
        for line in self.filtered(lambda x: x.changes and not x.tracking_supported):
            raise ValidationError(
                self.env._(
                    'Changes of the field "%(field)s" can not be logged in the chatter (type %(type)s).',
                    field=line.field_id.field_description,
                    type=line.field_id.ttype,
                )
            )
