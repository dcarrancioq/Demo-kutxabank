-- CreateTable
CREATE TABLE "gsim_accounts" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "group_id" INTEGER,
    "account_number" TEXT,
    "parent_deposit" REAL,
    "child_accounts_count" INTEGER,
    "accepting_child" BOOLEAN,
    "savings_status_id" INTEGER,
    "application_id" REAL
);

-- CreateTable
CREATE TABLE "m_deposit_account_on_hold_transaction" (
    "created_by" INTEGER,
    "last_modified_by" INTEGER,
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "amount" REAL,
    "transaction_type_enum" INTEGER,
    "transaction_date" TEXT,
    "is_reversed" BOOLEAN,
    "created_date" DATETIME
);

-- CreateTable
CREATE TABLE "m_deposit_account_recurring_detail" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "mandatory_recommended_deposit_amount" REAL,
    "is_mandatory" BOOLEAN,
    "allow_withdrawal" BOOLEAN,
    "adjust_advance_towards_future_payments" BOOLEAN,
    "is_calendar_inherited" BOOLEAN,
    "total_overdue_amount" REAL,
    "no_of_overdue_installments" INTEGER
);

-- CreateTable
CREATE TABLE "m_deposit_account_term_and_preclosure" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "min_deposit_term" INTEGER,
    "max_deposit_term" INTEGER,
    "min_deposit_term_type_enum" INTEGER,
    "max_deposit_term_type_enum" INTEGER,
    "in_multiples_of_deposit_term" INTEGER,
    "in_multiples_of_deposit_term_type_enum" INTEGER,
    "pre_closure_penal_applicable" BOOLEAN,
    "pre_closure_penal_interest" REAL,
    "pre_closure_penal_interest_on_enum" INTEGER,
    "deposit_period" INTEGER,
    "deposit_period_frequency_enum" INTEGER,
    "deposit_amount" REAL,
    "maturity_amount" REAL,
    "maturity_date" TEXT,
    "on_account_closure_enum" INTEGER,
    "expected_firstdepositon_date" TEXT,
    "transfer_interest_to_linked_account" BOOLEAN,
    "transfer_to_savings_account_id" INTEGER,
    "is_rate_chart_overridden" BOOLEAN
);

-- CreateTable
CREATE TABLE "m_deposit_product_interest_rate_chart" (
    "deposit_product_id" INTEGER NOT NULL,
    "interest_rate_chart_id" INTEGER NOT NULL,

    PRIMARY KEY ("deposit_product_id", "interest_rate_chart_id")
);

-- CreateTable
CREATE TABLE "m_deposit_product_recurring_detail" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_product_id" INTEGER,
    "is_mandatory" BOOLEAN,
    "allow_withdrawal" BOOLEAN,
    "adjust_advance_towards_future_payments" BOOLEAN
);

-- CreateTable
CREATE TABLE "m_deposit_product_term_and_preclosure" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_product_id" INTEGER,
    "min_deposit_term" INTEGER,
    "max_deposit_term" INTEGER,
    "min_deposit_term_type_enum" INTEGER,
    "max_deposit_term_type_enum" INTEGER,
    "in_multiples_of_deposit_term" INTEGER,
    "in_multiples_of_deposit_term_type_enum" INTEGER,
    "pre_closure_penal_applicable" BOOLEAN,
    "pre_closure_penal_interest" REAL,
    "pre_closure_penal_interest_on_enum" INTEGER,
    "min_deposit_amount" REAL,
    "max_deposit_amount" REAL,
    "deposit_amount" REAL
);

-- CreateTable
CREATE TABLE "m_mandatory_savings_schedule" (
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "fromdate" TEXT,
    "duedate" TEXT,
    "installment" INTEGER,
    "deposit_amount" REAL,
    "deposit_amount_completed_derived" REAL,
    "total_paid_in_advance_derived" REAL,
    "total_paid_late_derived" REAL,
    "completed_derived" BOOLEAN,
    "obligations_met_on_date" TEXT,
    "createdby_id" INTEGER,
    "created_date" DATETIME,
    "lastmodified_date" DATETIME,
    "lastmodifiedby_id" INTEGER
);

-- CreateTable
CREATE TABLE "m_savings_account" (
    "reason_for_block" TEXT,
    "max_allowed_lien_limit" REAL,
    "is_lien_allowed" BOOLEAN,
    "created_by" INTEGER,
    "last_modified_by" INTEGER,
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "account_no" TEXT,
    "external_id" TEXT,
    "client_id" INTEGER,
    "group_id" INTEGER,
    "gsim_id" INTEGER,
    "product_id" INTEGER,
    "field_officer_id" INTEGER,
    "status_enum" INTEGER,
    "sub_status_enum" INTEGER,
    "account_type_enum" INTEGER,
    "deposit_type_enum" INTEGER,
    "submittedon_date" TEXT,
    "submittedon_userid" INTEGER,
    "approvedon_date" TEXT,
    "approvedon_userid" INTEGER,
    "rejectedon_date" TEXT,
    "rejectedon_userid" INTEGER,
    "withdrawnon_date" TEXT,
    "withdrawnon_userid" INTEGER,
    "activatedon_date" TEXT,
    "activatedon_userid" INTEGER,
    "closedon_date" TEXT,
    "closedon_userid" INTEGER,
    "currency_code" TEXT,
    "currency_digits" INTEGER,
    "currency_multiplesof" INTEGER,
    "nominal_annual_interest_rate" REAL,
    "interest_compounding_period_enum" INTEGER,
    "interest_posting_period_enum" INTEGER,
    "interest_calculation_type_enum" INTEGER,
    "interest_calculation_days_in_year_type_enum" INTEGER,
    "min_required_opening_balance" REAL,
    "lockin_period_frequency" REAL,
    "lockin_period_frequency_enum" INTEGER,
    "withdrawal_fee_for_transfer" BOOLEAN,
    "allow_overdraft" BOOLEAN,
    "overdraft_limit" REAL,
    "nominal_annual_interest_rate_overdraft" REAL,
    "min_overdraft_for_interest_calculation" REAL,
    "lockedin_until_date_derived" TEXT,
    "total_deposits_derived" REAL,
    "total_withdrawals_derived" REAL,
    "total_withdrawal_fees_derived" REAL,
    "total_fees_charge_derived" REAL,
    "total_penalty_charge_derived" REAL,
    "total_annual_fees_derived" REAL,
    "total_interest_earned_derived" REAL,
    "total_interest_posted_derived" REAL,
    "total_overdraft_interest_derived" REAL,
    "total_withhold_tax_derived" REAL,
    "account_balance_derived" REAL,
    "min_required_balance" REAL,
    "enforce_min_required_balance" BOOLEAN,
    "min_balance_for_interest_calculation" REAL,
    "start_interest_calculation_date" TEXT,
    "on_hold_funds_derived" REAL,
    "version" INTEGER,
    "withhold_tax" BOOLEAN,
    "tax_group_id" INTEGER,
    "last_interest_calculation_date" TEXT,
    "total_savings_amount_on_hold" REAL,
    "interest_posted_till_date" TEXT,
    "accrued_till_date" TEXT,
    "last_closed_business_date" TEXT
);

-- CreateTable
CREATE TABLE "m_savings_account_charge" (
    "created_by" INTEGER,
    "last_modified_by" INTEGER,
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "charge_id" INTEGER,
    "is_penalty" BOOLEAN,
    "charge_time_enum" INTEGER,
    "charge_due_date" TEXT,
    "fee_on_month" INTEGER,
    "fee_on_day" INTEGER,
    "fee_interval" INTEGER,
    "free_withdrawal_count" INTEGER,
    "charge_reset_date" TEXT,
    "charge_calculation_enum" INTEGER,
    "calculation_percentage" REAL,
    "calculation_on_amount" REAL,
    "amount" REAL,
    "amount_paid_derived" REAL,
    "amount_waived_derived" REAL,
    "amount_writtenoff_derived" REAL,
    "amount_outstanding_derived" REAL,
    "is_paid_derived" BOOLEAN,
    "waived" BOOLEAN,
    "is_active" BOOLEAN,
    "inactivated_on_date" TEXT
);

-- CreateTable
CREATE TABLE "m_savings_account_charge_paid_by" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_transaction_id" INTEGER,
    "savings_account_charge_id" INTEGER,
    "amount" REAL
);

-- CreateTable
CREATE TABLE "m_savings_account_interest_rate_chart" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "name" TEXT,
    "description" TEXT,
    "from_date" TEXT,
    "end_date" TEXT,
    "is_primary_grouping_by_amount" BOOLEAN
);

-- CreateTable
CREATE TABLE "m_savings_account_interest_rate_slab" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_interest_rate_chart_id" INTEGER,
    "description" TEXT,
    "period_type_enum" INTEGER,
    "from_period" INTEGER,
    "to_period" INTEGER,
    "amount_range_from" REAL,
    "amount_range_to" REAL,
    "annual_interest_rate" REAL,
    "currency_code" TEXT
);

-- CreateTable
CREATE TABLE "m_savings_account_locks" (
    "savings_id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "lock_owner" TEXT,
    "lock_placed_on_cob_business_date" TEXT,
    "error" TEXT,
    "stacktrace" TEXT,
    "version" INTEGER,
    "lock_placed_on" DATETIME
);

-- CreateTable
CREATE TABLE "m_savings_account_transaction" (
    "original_transaction_id" INTEGER,
    "is_reversal" BOOLEAN,
    "reason_for_block" TEXT,
    "is_lien_transaction" BOOLEAN,
    "submitted_on_date" TEXT,
    "last_modified_by" INTEGER,
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "transaction_time" DATETIME,
    "transaction_time_offset" INTEGER,
    "is_force_transaction" BOOLEAN,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER,
    "office_id" INTEGER,
    "payment_detail_id" INTEGER,
    "transaction_type_enum" INTEGER,
    "is_reversed" BOOLEAN,
    "transaction_date" TEXT,
    "amount" REAL,
    "overdraft_amount_derived" REAL,
    "balance_end_date_derived" TEXT,
    "balance_number_of_days_derived" INTEGER,
    "running_balance_derived" REAL,
    "cumulative_balance_derived" REAL,
    "created_date" DATETIME,
    "appuser_id" INTEGER,
    "is_manual" BOOLEAN,
    "release_id_of_hold_amount" INTEGER,
    "is_loan_disbursement" BOOLEAN,
    "ref_no" TEXT,
    "external_id" TEXT
);

-- CreateTable
CREATE TABLE "m_savings_account_transaction_tax_details" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_transaction_id" INTEGER,
    "tax_component_id" INTEGER,
    "amount" REAL
);

-- CreateTable
CREATE TABLE "m_savings_interest_incentives" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "deposit_account_interest_rate_slab_id" INTEGER,
    "entiry_type" INTEGER,
    "attribute_name" INTEGER,
    "condition_type" INTEGER,
    "attribute_value" TEXT,
    "incentive_type" INTEGER,
    "amount" REAL
);

-- CreateTable
CREATE TABLE "m_savings_officer_assignment_history" (
    "created_on_utc" DATETIME,
    "last_modified_on_utc" DATETIME,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "account_id" INTEGER,
    "savings_officer_id" INTEGER,
    "start_date" TEXT,
    "end_date" TEXT,
    "createdby_id" INTEGER,
    "created_date" DATETIME,
    "lastmodified_date" DATETIME,
    "lastmodifiedby_id" INTEGER
);

-- CreateTable
CREATE TABLE "m_savings_product" (
    "max_allowed_lien_limit" REAL,
    "is_lien_allowed" BOOLEAN,
    "start_date" TEXT,
    "close_date" TEXT,
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT,
    "short_name" TEXT,
    "description" TEXT,
    "deposit_type_enum" INTEGER,
    "currency_code" TEXT,
    "currency_digits" INTEGER,
    "currency_multiplesof" INTEGER,
    "nominal_annual_interest_rate" REAL,
    "interest_compounding_period_enum" INTEGER,
    "interest_posting_period_enum" INTEGER,
    "interest_calculation_type_enum" INTEGER,
    "interest_calculation_days_in_year_type_enum" INTEGER,
    "min_required_opening_balance" REAL,
    "lockin_period_frequency" REAL,
    "lockin_period_frequency_enum" INTEGER,
    "accounting_type" INTEGER,
    "withdrawal_fee_amount" REAL,
    "withdrawal_fee_type_enum" INTEGER,
    "withdrawal_fee_for_transfer" BOOLEAN,
    "allow_overdraft" BOOLEAN,
    "overdraft_limit" REAL,
    "nominal_annual_interest_rate_overdraft" REAL,
    "min_overdraft_for_interest_calculation" REAL,
    "min_required_balance" REAL,
    "enforce_min_required_balance" BOOLEAN,
    "min_balance_for_interest_calculation" REAL,
    "withhold_tax" BOOLEAN,
    "tax_group_id" INTEGER,
    "is_dormancy_tracking_active" BOOLEAN,
    "days_to_inactive" INTEGER,
    "days_to_dormancy" INTEGER,
    "days_to_escheat" INTEGER
);

-- CreateTable
CREATE TABLE "m_savings_product_charge" (
    "savings_product_id" INTEGER NOT NULL,
    "charge_id" INTEGER NOT NULL,

    PRIMARY KEY ("savings_product_id", "charge_id")
);

-- CreateTable
CREATE TABLE "ext_office" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL
);

-- CreateTable
CREATE TABLE "ext_client" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "office_id" INTEGER NOT NULL,
    "firstname" TEXT,
    "lastname" TEXT,
    "display_name" TEXT NOT NULL,
    "status_enum" INTEGER NOT NULL,
    "activation_date" TEXT,
    "submitted_on_date" TEXT,
    "legal_form_enum" INTEGER
);

-- CreateTable
CREATE TABLE "ext_group" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "office_id" INTEGER NOT NULL,
    "name" TEXT NOT NULL,
    "status_enum" INTEGER NOT NULL,
    "activation_date" TEXT,
    "members" TEXT NOT NULL DEFAULT '[]'
);

-- CreateTable
CREATE TABLE "ext_staff" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "office_id" INTEGER NOT NULL,
    "firstname" TEXT NOT NULL,
    "lastname" TEXT NOT NULL,
    "display_name" TEXT NOT NULL,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "joining_date" TEXT
);

-- CreateTable
CREATE TABLE "ext_payment_type" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "is_cash" BOOLEAN NOT NULL DEFAULT false
);

-- CreateTable
CREATE TABLE "ext_payment_detail" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "payment_type_id" INTEGER,
    "account_number" TEXT,
    "check_number" TEXT,
    "receipt_number" TEXT,
    "bank_number" TEXT,
    "routing_code" TEXT
);

-- CreateTable
CREATE TABLE "ext_charge" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "currency_code" TEXT NOT NULL,
    "charge_applies_to_enum" INTEGER NOT NULL,
    "charge_time_enum" INTEGER NOT NULL,
    "charge_calculation_enum" INTEGER NOT NULL,
    "charge_payment_mode" INTEGER NOT NULL DEFAULT 0,
    "amount" REAL NOT NULL,
    "fee_on_month" INTEGER,
    "fee_on_day" INTEGER,
    "fee_interval" INTEGER,
    "is_penalty" BOOLEAN NOT NULL DEFAULT false,
    "is_active" BOOLEAN NOT NULL DEFAULT true
);

-- CreateTable
CREATE TABLE "ext_interest_rate_chart" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT,
    "description" TEXT,
    "from_date" TEXT NOT NULL,
    "end_date" TEXT,
    "is_primary_grouping_by_amount" BOOLEAN NOT NULL DEFAULT false
);

-- CreateTable
CREATE TABLE "ext_interest_rate_slab" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "interest_rate_chart_id" INTEGER NOT NULL,
    "description" TEXT,
    "period_type_enum" INTEGER,
    "from_period" INTEGER,
    "to_period" INTEGER,
    "amount_range_from" REAL,
    "amount_range_to" REAL,
    "annual_interest_rate" REAL NOT NULL,
    "currency_code" TEXT NOT NULL
);

-- CreateTable
CREATE TABLE "ext_appuser" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "username" TEXT NOT NULL,
    "password_hash" TEXT NOT NULL,
    "firstname" TEXT NOT NULL,
    "lastname" TEXT NOT NULL,
    "email" TEXT,
    "office_id" INTEGER NOT NULL DEFAULT 1,
    "roles" TEXT NOT NULL DEFAULT '[]',
    "password_never_expires" BOOLEAN NOT NULL DEFAULT false
);

-- CreateTable
CREATE TABLE "ext_role" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "permissions" TEXT NOT NULL DEFAULT '[]'
);

-- CreateTable
CREATE TABLE "ext_configuration" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "enabled" BOOLEAN NOT NULL,
    "value" INTEGER,
    "description" TEXT,
    "trap_door" BOOLEAN NOT NULL DEFAULT false
);

-- CreateTable
CREATE TABLE "ext_job" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "short_name" TEXT NOT NULL,
    "display_name" TEXT NOT NULL,
    "cron" TEXT NOT NULL,
    "active" BOOLEAN NOT NULL
);

-- CreateTable
CREATE TABLE "ext_job_run" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "job_id" INTEGER NOT NULL,
    "start_time" DATETIME NOT NULL,
    "end_time" DATETIME,
    "status" TEXT NOT NULL,
    "error_log" TEXT
);

-- CreateTable
CREATE TABLE "ext_external_event" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "type" TEXT NOT NULL,
    "category" TEXT NOT NULL,
    "aggregate_root_id" INTEGER NOT NULL,
    "business_date" TEXT NOT NULL,
    "created_at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "data" TEXT NOT NULL
);

-- CreateTable
CREATE TABLE "ext_note" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER NOT NULL,
    "note" TEXT NOT NULL,
    "created_at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- CreateTable
CREATE TABLE "ext_import_document" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "entity" TEXT NOT NULL,
    "file_name" TEXT NOT NULL,
    "rows" INTEGER NOT NULL,
    "created_at" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- CreateTable
CREATE TABLE "ext_calendar" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "savings_account_id" INTEGER NOT NULL,
    "start_date" TEXT NOT NULL,
    "frequency_type" INTEGER NOT NULL,
    "repeat_every" INTEGER NOT NULL
);

-- CreateIndex
CREATE UNIQUE INDEX "ext_charge_name_key" ON "ext_charge"("name");

-- CreateIndex
CREATE UNIQUE INDEX "ext_appuser_username_key" ON "ext_appuser"("username");

-- CreateIndex
CREATE UNIQUE INDEX "ext_role_name_key" ON "ext_role"("name");

-- CreateIndex
CREATE UNIQUE INDEX "ext_configuration_name_key" ON "ext_configuration"("name");

-- CreateIndex
CREATE UNIQUE INDEX "ext_job_name_key" ON "ext_job"("name");

-- CreateIndex
CREATE UNIQUE INDEX "ext_calendar_savings_account_id_key" ON "ext_calendar"("savings_account_id");

