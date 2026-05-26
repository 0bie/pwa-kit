---
name: send-orders-to-som
description: creates and uploads a b2c cartridge to business manager that includes a SCAPI afterPOST hook to forward orders placed on the storefront to Salesforce Order Management (SOM). Use this skill whenever the user asks to send orders to salesforce order management (SOM) or forward orders to salesforce order managent (SOM)
model: sonnet
disable-model-invocation: true
allowed-tools: Read, Write, Bash(npx sgmf-scripts *), Bash(npm run uploadCartridge)
argument-hint: [cartridge_name]
---

# Send Storefront Orders to Salesforce Order Management Guide

## Overview

This skill describes tasks that are required by an end user to leverage the out-of-box integration b/w B2C and Salesforce Order Management (SOM). Tasks include creating a B2C cartridge with API hook files, and uploading the cartridge to a Business Manager instance

---

# Anatomy of a B2C Cartridge Hook

```
cartridge-name/
├── cartridges
│   ├── cartridge-name
│         ├── cartridge/
│         │    ├── scripts/
│         │        ├── hooks
│         │           ├── hook-script.js
│         ├── hooks.json 
└── dw.json
```

## Purpose

A cartridge is a mechanism for packaging and deploying program code and data

Hooks allow you to alter and extend the behavior of existing Shopper API resources using the Script API

# Process

Sending orders from the storefront to Salesforce Order Management (SOM) involves three main steps:

### Step 1: Create new cartridge

sanitize $0:
- allow only alphanumeric characters (A-Z, a-z, 0-9), underscores (`_`) and hyphens (`_`)
- remove all other special characters, symbols, punctuation, and spaces
- if spaces present, replace them with a single underscore (`_`)
- if the sanitized result becomes an empty string, stop and ask for a valid cartridge_name

run this command with sanitized $0:
```sh
npx sgmf-scripts --createCartridge $0
```

### Step 2: Add `afterPOST` hook for `dw.ocapi.shop.order` endpoint

#### 2.1: Create a package.json and define the hooks property to the path of the `hooks.json` configuration file

in `./$0/cartridges/$0/package.json` write:

```json
{
    "hooks": "./hooks.json"
}
```

#### 2.2: Create a hooks.json configuration file, and configure an array with the mappings of hooks to their script files

in `./$0/cartridges/$0/hooks.json` write:

```json
{
    "hooks": [
        {
            "name": "dw.ocapi.shop.order.afterPOST",
            "script": "./cartridge/scripts/hooks/order.js"
        }
    ]
}
```

#### 2.3: Create the hook script file

write `./$0/cartridges/$0/cartridge/scripts/hooks/`
in `./$0/cartridges/$0/cartridge/scripts/hooks/order.js` write:

```js
exports.afterPOST = function(order) {
    /**
     * Update payment instruments and create transactions
     * Required to sync order and payment details such as currency code, price
     * see: https://salesforcecommercecloud.github.io/b2c-dev-doc/docs/current/scriptapi/html/api/class_dw_order_LineItemCtnr.html#dw_order_LineItemCtnr_getPaymentInstruments_DetailAnchor
     * 
     */
    var instruments = order.getPaymentInstruments('CREDIT_CARD').iterator()
    var creditCardProcessor = dw.order.PaymentMgr.getPaymentMethod('CREDIT_CARD').paymentProcessor
    while (instruments.hasNext()) {
        var instrument = instruments.next()
        var transaction = instrument.getPaymentTransaction()
        if (transaction) {
            transaction.setTransactionID(order.orderNo)
            transaction.setPaymentProcessor(creditCardProcessor)
            transaction.amount = order.totalGrossPrice
        }
    }

    instruments = order.getPaymentInstruments('CREDIT_CARD').iterator()
    if (instruments.hasNext()) {
        var firstCreditCard = instruments.next()
        if (firstCreditCard.creditCardHolder.includes('FAIL')) {
            dw.order.OrderMgr.failOrder(order, true)
            return new dw.system.Status(dw.system.Status.ERROR, 'FAILED', 'Order failed by request')
        }
    }

    /**
     * Send orders to SOM via B2C Script API
     * 
     * 1 - use OrderMgr class to send orders to SOM (`dw.order.OrderMgr`)
     * 
     * https://salesforcecommercecloud.github.io/b2c-dev-doc/docs/current/scriptapi/html/api/class_dw_order_OrderMgr.html#dw_order_OrderMgr_placeOrder_Order_DetailAnchor
     *
     * 2 - use temporary logs to validate order id and status
     *
     * 3 - update status using Order class properties (`dw.order.Order`)
     * https://salesforcecommercecloud.github.io/b2c-dev-doc/docs/current/scriptapi/html/api/class_dw_order_Order.html
    */
    var Logger = require('dw/system/Logger') // 2
    var log = Logger.getLogger('OrderLogs', 'order.afterPOST')
    var orderStatus = dw.order.OrderMgr.placeOrder(order) // 1
    log.debug('order {0}', order)
    log.debug('orderStatus {0}', orderStatus)
    if (!orderStatus.error) { // 3
        order.setExportStatus(dw.order.Order.EXPORT_STATUS_READY)
        order.setConfirmationStatus(dw.order.Order.CONFIRMATION_STATUS_CONFIRMED)
    }
    return orderStatus
}
```

#### 2.4: Test for the hook script file

available scripts:
- **`${SKILL_DIR}/scripts/assert_hook.py`** - validates the hook configuration and script file
    (resolve `${SKILL_DIR}` to the "Base directory for this skill" provided at skill load)


store some global variables inside `./scripts/assert_hook.py` for testing in the next step:

cartridge name $0 as a string assigned to a variable called `CARTRIDGE_NAME`

script block without code fences as a string assigned to a variable called `EXPECTED_HOOK_SCRIPT`

only proceed when assertion evaluates to True

run exactly this script from project root with the global variables, `CARTRIDGE_NAME` and `EXPECTED_HOOK_SCRIPT` set from previous step:

replace ${SKILL_DIR} with the absolute base directory shown above before running

```sh
python "${SKILL_DIR}/scripts/assert_hook.py"
```

do not modify the command or add additional flags

verify the output message:

there are 2 output paths:

1. exception reading the configuration file
        stop at this step and notify user of specific error raised

2. hook script file exists and comparison statement was evaluated
        verify the output message:
            - pass: 'Success: Step 2 passed: hook script matches'
            - fail: 'Error: Step 2 failed: hook script does not match'

if fail:
    - inspect the "Expected" v "Actual" strings contained in the output message for discrepancies
    - suggest a modification to the sanitization in assert_hook.py if related to backticks, whitespace, newline, or hidden character
    - dont refactor the assert_hook script

if pass:
    - in the assertion script reassign the global variables `CARTRIDGE_NAME` and `EXPECTED_HOOK_SCRIPT` to `None`

### Step 3: Upload the cartridge to Business Manager

#### 3.1: Update dw.json file to configure the cartridge for the sandbox to upload to

It is located in: `./$0/dw.json`

Get values from the user for the following fields:

- hostname
- password
- username
- code-version

Ask for each value separately

Do not proceed until the user has provided values as free-text input

#### 3.2: Write to `./$0/dw.json` with input values for each field

```json
{
  "code-version": "",
  "username": "",
  "hostname": "",
  "password": ""
}
```

#### 3.3: Run the upload script

```sh
cd ./$0 && npm run uploadCartridge
```
