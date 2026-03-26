# ⚠️ LICENSE BYPASS WARNING

## STOP - READ THIS BEFORE USING THIS FORK

This fork bypasses LocalStack's license validation for **DEVELOPMENT PURPOSES ONLY**.

### What's Being Bypassed?

This fork disables license checks to enable CloudFormation v2 and other Pro features without a valid LocalStack Pro license.

```bash
# These environment variables bypass license checks:
SERVICES=cloudformation
STRICT_SERVICE_LOADING=0
PROVIDER_OVERRIDE_CLOUDFORMATION=v2
```

### Legal Status

- ✅ **Apache License 2.0** covers the open source code
- ❌ **Pro features are NOT open source** and require a paid license
- ⚠️ **Bypassing licenses may violate LocalStack's commercial terms**

## Acceptable Use

### ✅ YES - Use for

- Local development and testing
- Contributing to LocalStack open source
- Learning and experimentation
- Personal projects

### ❌ NO - Do NOT use for

- **Production environments**
- **Commercial applications**
- **Client/customer work**
- **CI/CD pipelines (except evaluation)**
- **Any business use without proper licensing**

## Consequences of Misuse

Using this bypass inappropriately may result in:

- ⚖️ **Legal action** from LocalStack
- 💰 **Financial penalties** and back-payment
- 🚫 **Loss of vendor support**
- 📉 **Business reputation damage**
- 🔒 **Compliance violations**

## The Right Way to Use LocalStack

### For Development (Free)

```bash
# Official community edition
pip install localstack
localstack start
```

### For Production (Licensed)

1. Purchase license: <https://localstack.cloud/pricing>
2. Set API key: `export LOCALSTACK_API_KEY=your-key`
3. Use all features legally with support

## More Information

- **Full Compliance Guide**: [LICENSE_COMPLIANCE.md](LICENSE_COMPLIANCE.md)
- **LocalStack Pricing**: <https://localstack.cloud/pricing>
- **Original Repository**: <https://github.com/localstack/localstack>
- **Contact LocalStack**: <info@localstack.cloud>

---

**Remember**: Using Pro features without a license is like using commercial software with a cracked key.

**Support LocalStack** - If you find their tools valuable for your business, please purchase an appropriate license. This ensures the project's sustainability and your legal compliance.

---

*This fork displays warnings to prevent accidental misuse. The fork maintainer does not endorse or support license violations.*
