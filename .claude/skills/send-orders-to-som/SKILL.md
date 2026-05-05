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

use $0 as cartridge name

```sh
npx sgmf-scripts --createCartridge $0
```

### Step 2: Add `afterPOST` hook for `dw.ocapi.shop.order` endpoint

#### 2.1: Create a package.json and define the hooks property to the path of the `hooks.json` configuration file

```sh
touch ./$0/cartridges/$0/package.json
```

in package.json write:

```json
{
    "hooks": "./hooks.json"
}
```

#### 2.2: Create a hooks.json configuration file, and configure an array with the mappings of hooks to their script files

```sh
touch ./$0/cartridges/$0/hooks.json
```

in hooks.json write:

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

```sh
mkdir ./$0/cartridges/$0/cartridge/scripts/hooks/ && touch ./$0/cartridges/$0/cartridge/scripts/hooks/order.js
```

in order.js write:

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

### Step 3: Upload the cartridge to Business Manager

#### 3.1: Update dw.json file to configure the cartridge for the sandbox to upload to

It is located in: ./$0/dw.json

Get values from the user for the following fields:

- hostname
- password
- username
- code-version

Ask for each value separately

Do not proceed until the user has provided values as free-text input

#### 3.2: Write to ./$0/dw.json with input values for each field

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
