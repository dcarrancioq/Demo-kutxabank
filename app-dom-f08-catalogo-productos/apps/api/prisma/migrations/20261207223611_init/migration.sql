-- CreateTable
CREATE TABLE "m_fund" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "external_id" TEXT
);

-- CreateTable
CREATE TABLE "m_rate" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "percentage" REAL NOT NULL,
    "product_apply" INTEGER NOT NULL,
    "active" BOOLEAN NOT NULL DEFAULT true,
    "created_date" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lastmodified_date" DATETIME NOT NULL
);

-- CreateTable
CREATE TABLE "m_floating_rates" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "is_base_lending_rate" BOOLEAN NOT NULL DEFAULT false,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "created_date" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lastmodified_date" DATETIME NOT NULL
);

-- CreateTable
CREATE TABLE "m_floating_rates_periods" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "floating_rates_id" INTEGER NOT NULL,
    "from_date" TEXT NOT NULL,
    "interest_rate" REAL NOT NULL,
    "is_differential_to_base_lending_rate" BOOLEAN NOT NULL DEFAULT false,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT "m_floating_rates_periods_floating_rates_id_fkey" FOREIGN KEY ("floating_rates_id") REFERENCES "m_floating_rates" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_tax_component" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "percentage" REAL NOT NULL,
    "debit_account_type_enum" INTEGER,
    "debit_account_id" INTEGER,
    "credit_account_type_enum" INTEGER,
    "credit_account_id" INTEGER,
    "start_date" TEXT NOT NULL,
    "created_date" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lastmodified_date" DATETIME NOT NULL
);

-- CreateTable
CREATE TABLE "m_tax_component_history" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "tax_component_id" INTEGER NOT NULL,
    "percentage" REAL NOT NULL,
    "start_date" TEXT NOT NULL,
    "end_date" TEXT NOT NULL,
    CONSTRAINT "m_tax_component_history_tax_component_id_fkey" FOREIGN KEY ("tax_component_id") REFERENCES "m_tax_component" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_tax_group" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "created_date" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lastmodified_date" DATETIME NOT NULL
);

-- CreateTable
CREATE TABLE "m_tax_group_mappings" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "tax_group_id" INTEGER NOT NULL,
    "tax_component_id" INTEGER NOT NULL,
    "start_date" TEXT NOT NULL,
    "end_date" TEXT,
    CONSTRAINT "m_tax_group_mappings_tax_group_id_fkey" FOREIGN KEY ("tax_group_id") REFERENCES "m_tax_group" ("id") ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT "m_tax_group_mappings_tax_component_id_fkey" FOREIGN KEY ("tax_component_id") REFERENCES "m_tax_component" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_charge" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "currency_code" TEXT NOT NULL,
    "charge_applies_to_enum" INTEGER NOT NULL,
    "charge_time_enum" INTEGER NOT NULL,
    "charge_calculation_enum" INTEGER NOT NULL,
    "charge_payment_mode_enum" INTEGER,
    "amount" REAL NOT NULL,
    "is_penalty" BOOLEAN NOT NULL DEFAULT false,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "is_deleted" BOOLEAN NOT NULL DEFAULT false,
    "min_cap" REAL,
    "max_cap" REAL,
    "fee_interval" INTEGER,
    "fee_frequency" INTEGER,
    "tax_group_id" INTEGER,
    CONSTRAINT "m_charge_tax_group_id_fkey" FOREIGN KEY ("tax_group_id") REFERENCES "m_tax_group" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "c_account_number_format" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "account_type_enum" INTEGER NOT NULL,
    "prefix_type_enum" INTEGER NOT NULL,
    "prefix_character" TEXT
);

-- CreateTable
CREATE TABLE "m_interest_rate_chart" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "description" TEXT,
    "from_date" TEXT NOT NULL,
    "end_date" TEXT,
    "is_primary_grouping_by_amount" BOOLEAN NOT NULL DEFAULT false
);

-- CreateTable
CREATE TABLE "m_interest_rate_slab" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "interest_rate_chart_id" INTEGER NOT NULL,
    "description" TEXT,
    "period_type_enum" INTEGER,
    "from_period" INTEGER,
    "to_period" INTEGER,
    "amount_range_from" REAL,
    "amount_range_to" REAL,
    "annual_interest_rate" REAL NOT NULL,
    "currency_code" TEXT NOT NULL,
    CONSTRAINT "m_interest_rate_slab_interest_rate_chart_id_fkey" FOREIGN KEY ("interest_rate_chart_id") REFERENCES "m_interest_rate_chart" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_product_loan" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "short_name" TEXT NOT NULL,
    "external_id" TEXT,
    "description" TEXT,
    "fund_id" INTEGER,
    "start_date" TEXT,
    "close_date" TEXT,
    "include_in_borrower_cycle" BOOLEAN NOT NULL DEFAULT false,
    "currency_code" TEXT NOT NULL,
    "currency_digits" INTEGER NOT NULL,
    "currency_multiplesof" INTEGER,
    "principal_amount" REAL NOT NULL,
    "min_principal_amount" REAL,
    "max_principal_amount" REAL,
    "number_of_repayments" INTEGER NOT NULL,
    "min_number_of_repayments" INTEGER,
    "max_number_of_repayments" INTEGER,
    "repay_every" INTEGER NOT NULL,
    "repayment_period_frequency_enum" INTEGER NOT NULL,
    "is_linked_to_floating_interest_rates" BOOLEAN NOT NULL DEFAULT false,
    "nominal_interest_rate_per_period" REAL,
    "min_nominal_interest_rate_per_period" REAL,
    "max_nominal_interest_rate_per_period" REAL,
    "interest_period_frequency_enum" INTEGER,
    "floating_rates_id" INTEGER,
    "interest_rate_differential" REAL,
    "min_differential_lending_rate" REAL,
    "default_differential_lending_rate" REAL,
    "max_differential_lending_rate" REAL,
    "is_floating_interest_rate_calculation_allowed" BOOLEAN NOT NULL DEFAULT false,
    "amortization_method_enum" INTEGER NOT NULL,
    "interest_method_enum" INTEGER NOT NULL,
    "interest_calculated_in_period_enum" INTEGER NOT NULL,
    "interest_recalculation_enabled" BOOLEAN NOT NULL DEFAULT false,
    "loan_transaction_strategy_code" TEXT NOT NULL,
    "grace_on_principal_periods" INTEGER,
    "grace_on_interest_periods" INTEGER,
    "arrearstolerance_amount" REAL,
    "days_in_year_enum" INTEGER NOT NULL,
    "days_in_month_enum" INTEGER NOT NULL,
    "accounting_type" INTEGER NOT NULL,
    CONSTRAINT "m_product_loan_fund_id_fkey" FOREIGN KEY ("fund_id") REFERENCES "m_fund" ("id") ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT "m_product_loan_floating_rates_id_fkey" FOREIGN KEY ("floating_rates_id") REFERENCES "m_floating_rates" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_product_loan_charge" (
    "product_loan_id" INTEGER NOT NULL,
    "charge_id" INTEGER NOT NULL,

    PRIMARY KEY ("product_loan_id", "charge_id"),
    CONSTRAINT "m_product_loan_charge_product_loan_id_fkey" FOREIGN KEY ("product_loan_id") REFERENCES "m_product_loan" ("id") ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT "m_product_loan_charge_charge_id_fkey" FOREIGN KEY ("charge_id") REFERENCES "m_charge" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_product_mix" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "product_id" INTEGER NOT NULL,
    "restricted_product_id" INTEGER NOT NULL,
    CONSTRAINT "m_product_mix_product_id_fkey" FOREIGN KEY ("product_id") REFERENCES "m_product_loan" ("id") ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT "m_product_mix_restricted_product_id_fkey" FOREIGN KEY ("restricted_product_id") REFERENCES "m_product_loan" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_wc_loan_product" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "short_name" TEXT NOT NULL,
    "external_id" TEXT,
    "description" TEXT,
    "fund_id" INTEGER,
    "start_date" TEXT,
    "close_date" TEXT,
    "currency_code" TEXT NOT NULL,
    "currency_digits" INTEGER NOT NULL,
    "currency_multiplesof" INTEGER,
    "amortization_type" INTEGER NOT NULL,
    "npv_day_count" INTEGER NOT NULL,
    "principal_amount" REAL NOT NULL,
    "min_principal_amount" REAL,
    "max_principal_amount" REAL,
    "period_payment_rate" REAL NOT NULL,
    "min_period_payment_rate" REAL,
    "max_period_payment_rate" REAL,
    "discount" REAL,
    "repayment_every" INTEGER NOT NULL,
    "repayment_frequency_enum" INTEGER NOT NULL,
    "delinquency_grace_days" INTEGER,
    "accounting_type" INTEGER NOT NULL,
    CONSTRAINT "m_wc_loan_product_fund_id_fkey" FOREIGN KEY ("fund_id") REFERENCES "m_fund" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_share_product" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "name" TEXT NOT NULL,
    "short_name" TEXT NOT NULL,
    "external_id" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "currency_code" TEXT NOT NULL,
    "currency_digits" INTEGER NOT NULL,
    "currency_multiplesof" INTEGER,
    "total_shares" INTEGER NOT NULL,
    "issued_shares" INTEGER NOT NULL,
    "unit_price" REAL NOT NULL,
    "capital_amount" REAL NOT NULL,
    "minimum_client_shares" INTEGER,
    "nominal_client_shares" INTEGER NOT NULL,
    "maximum_client_shares" INTEGER,
    "allow_dividends_inactive_clients" BOOLEAN NOT NULL DEFAULT false,
    "lockin_period_frequency" INTEGER,
    "lockin_period_frequency_enum" INTEGER,
    "accounting_type" INTEGER NOT NULL
);

-- CreateTable
CREATE TABLE "m_share_product_market_price" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "product_id" INTEGER NOT NULL,
    "from_date" TEXT NOT NULL,
    "share_value" REAL NOT NULL,
    CONSTRAINT "m_share_product_market_price_product_id_fkey" FOREIGN KEY ("product_id") REFERENCES "m_share_product" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateTable
CREATE TABLE "m_share_product_dividend_pay_out" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "product_id" INTEGER NOT NULL,
    "amount" REAL NOT NULL,
    "dividend_period_start_date" TEXT NOT NULL,
    "dividend_period_end_date" TEXT NOT NULL,
    "status" INTEGER NOT NULL DEFAULT 1,
    "created_date" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "m_share_product_dividend_pay_out_product_id_fkey" FOREIGN KEY ("product_id") REFERENCES "m_share_product" ("id") ON DELETE CASCADE ON UPDATE CASCADE
);

-- CreateIndex
CREATE UNIQUE INDEX "m_fund_name_key" ON "m_fund"("name");

-- CreateIndex
CREATE UNIQUE INDEX "m_fund_external_id_key" ON "m_fund"("external_id");

-- CreateIndex
CREATE UNIQUE INDEX "m_floating_rates_name_key" ON "m_floating_rates"("name");

-- CreateIndex
CREATE UNIQUE INDEX "c_account_number_format_account_type_enum_key" ON "c_account_number_format"("account_type_enum");

-- CreateIndex
CREATE UNIQUE INDEX "m_product_loan_name_key" ON "m_product_loan"("name");

-- CreateIndex
CREATE UNIQUE INDEX "m_product_loan_short_name_key" ON "m_product_loan"("short_name");

-- CreateIndex
CREATE UNIQUE INDEX "m_product_loan_external_id_key" ON "m_product_loan"("external_id");

-- CreateIndex
CREATE UNIQUE INDEX "m_product_mix_product_id_restricted_product_id_key" ON "m_product_mix"("product_id", "restricted_product_id");

-- CreateIndex
CREATE UNIQUE INDEX "m_wc_loan_product_name_key" ON "m_wc_loan_product"("name");

-- CreateIndex
CREATE UNIQUE INDEX "m_wc_loan_product_short_name_key" ON "m_wc_loan_product"("short_name");

-- CreateIndex
CREATE UNIQUE INDEX "m_wc_loan_product_external_id_key" ON "m_wc_loan_product"("external_id");

-- CreateIndex
CREATE UNIQUE INDEX "m_share_product_name_key" ON "m_share_product"("name");
