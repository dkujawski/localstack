# LocalStack License Compliance and Fork Usage

## ⚠️ CRITICAL LEGAL NOTICE

This document outlines the license terms, compliance requirements, and potential ramifications of using this development fork, particularly regarding the license bypass mechanisms implemented for development purposes.

## Executive Summary

**DO NOT USE THIS FORK IN PRODUCTION OR COMMERCIAL ENVIRONMENTS**

This fork bypasses LocalStack's license checking mechanisms for development and testing purposes only. Using these bypasses in production, commercial, or non-development environments may violate:

1. LocalStack's commercial license terms
2. The End-User License Agreement (EULA)
3. Intellectual property rights
4. Service level agreements

## LocalStack Licensing Model

### Open Source License

LocalStack is licensed under the **Apache License 2.0** (see `LICENSE.txt`), which allows:

- ✅ Use for any purpose
- ✅ Distribution and modification
- ✅ Private and commercial use
- ✅ Patent use

**However**, LocalStack operates under a **dual licensing model**:

### Community Edition vs Pro Edition

LocalStack offers two editions:

1. **Community Edition (Free/Open Source)**
   - Basic AWS service emulation
   - Limited feature set
   - No commercial support
   - Covered by Apache License 2.0

2. **Pro Edition (Commercial/Licensed)**
   - Advanced AWS services
   - Enhanced CloudFormation support (including v2 engine)
   - Extended API coverage
   - Commercial support
   - Requires paid license

### What This Fork Bypasses

This fork implements environment variable overrides that bypass license checks:

```bash
SERVICES=cloudformation          # Force enables CloudFormation
STRICT_SERVICE_LOADING=0         # Disables license validation
PROVIDER_OVERRIDE_CLOUDFORMATION=v2  # Forces Pro-only v2 engine
```

These bypasses:

- **Disable license validation checks**
- **Enable Pro-only features without a valid license**
- **Circumvent intended access controls**

## Legal and Ethical Considerations

### 1. Apache License 2.0 Compliance

The Apache License 2.0 allows modification and redistribution but does NOT grant rights to:

- Circumvent access control mechanisms
- Use proprietary/licensed features without authorization
- Violate additional license agreements (like the EULA)

### 2. End-User License Agreement (EULA)

Per the EULA (see `docs/end_user_license_agreement/README.md`):

> "You may use, extend, and redistribute this software under the terms of the Apache License 2.0"

BUT the EULA also states:

> "Note that this EULA only refers to the free, open source version of the Software, whereas any commercial offerings shall be covered in separate license agreements."

**Pro features are NOT covered by the Apache License or open source EULA.**

### 3. CloudFormation v2 Engine

The CloudFormation v2 engine is a **Pro-only feature**. The bypass in this fork enables access to:

- Advanced CloudFormation deployment engine
- Enhanced resource support
- Pro-tier CloudFormation capabilities

**These features require a valid LocalStack Pro license.**

## Permitted Use Cases for This Fork

### ✅ ALLOWED

1. **Local Development and Testing**
   - Developing contributions to LocalStack open source
   - Testing CloudFormation v2 engine changes
   - Learning and educational purposes
   - Personal experimentation

2. **Open Source Contribution**
   - Bug fixes for LocalStack community edition
   - Feature development for open source components
   - Testing patches before submitting PRs

3. **Internal Testing**
   - Evaluating CloudFormation compatibility
   - Proof-of-concept development
   - Pre-purchase evaluation (with intent to license if used)

### ❌ PROHIBITED

1. **Production Use**
   - Deploying applications to production using bypassed features
   - Running production workloads
   - Production CI/CD pipelines
   - Customer-facing services

2. **Commercial Use**
   - Providing services to clients
   - Using in commercial products
   - Reselling or redistributing Pro features
   - Commercial consulting work

3. **Circumventing License for Business Use**
   - Using Pro features without proper licensing
   - Avoiding license fees for business operations
   - Extended use beyond evaluation period

## Potential Ramifications of Misuse

### Legal Consequences

1. **License Violation**
   - Breach of LocalStack's commercial license terms
   - Potential copyright infringement claims
   - Contract violations

2. **Financial Liability**
   - Back payment for unlicensed use
   - Statutory damages
   - Legal fees and penalties

3. **Civil Action**
   - Injunctive relief (forced cessation of use)
   - Monetary damages
   - Court costs and attorney fees

### Business Consequences

1. **Reputation Risk**
   - Brand damage from license violations
   - Loss of trust with LocalStack community
   - Negative publicity

2. **Operational Risk**
   - Forced removal of LocalStack from production
   - Service disruptions
   - Emergency migration costs
   - No vendor support for issues

3. **Audit and Compliance**
   - Failed software audits
   - Compliance violations (SOC2, ISO, etc.)
   - Customer contract breaches

### Technical Consequences

1. **No Support**
   - No access to LocalStack support team
   - No bug fixes or updates
   - No security patches
   - Community support may refuse to help with unlicensed use

2. **Instability**
   - Bypassed features may not work correctly
   - Breaking changes without warning
   - Incompatibility with future versions

3. **Security Risks**
   - No security updates for Pro features
   - Potential vulnerabilities
   - Unpatched exploits

## Best Practices for Compliant Use

### For Developers

1. **Use Only for Development**

   ```bash
   # Always include fork warnings
   export LOCALSTACK_FORK_DEV=1
   ./install-fork.sh
   ```

2. **Never Deploy to Production**
   - Use official LocalStack releases for production
   - Purchase appropriate licenses for production use
   - Keep development and production environments separate

3. **Respect License Boundaries**
   - Understand what's Community vs Pro
   - Don't redistribute Pro features
   - Contribute improvements back to open source

### For Organizations

1. **Purchase Appropriate Licenses**
   - Evaluate LocalStack Pro properly
   - Purchase licenses for production use
   - Maintain valid license agreements

2. **Implement Controls**
   - Prevent production deployment of unlicensed builds
   - Audit development environments
   - Train developers on license compliance

3. **Document Usage**
   - Track where fork is used
   - Maintain compliance records
   - Regular license audits

## How to Use LocalStack Legally

### Community Edition (Free)

For free, licensed use:

```bash
# Install official community edition
pip install localstack

# Use only community-tier services
localstack start
```

### Pro Edition (Licensed)

For Pro features:

1. **Purchase a License**
   - Visit: <https://localstack.cloud/pricing>
   - Choose appropriate tier
   - Complete purchase

2. **Authenticate**

   ```bash
   export LOCALSTACK_API_KEY=your-api-key
   localstack start
   ```

3. **Use All Features Legally**
   - Full CloudFormation support
   - All Pro services
   - Commercial support
   - Peace of mind

## Disclaimer

This fork includes license bypass mechanisms **SOLELY FOR DEVELOPMENT AND TESTING PURPOSES**.

- ⚠️ **NOT FOR PRODUCTION USE**
- ⚠️ **NOT FOR COMMERCIAL USE**
- ⚠️ **NOT A SUBSTITUTE FOR A VALID LICENSE**

The maintainers of this fork:

- Do NOT endorse license violations
- Do NOT provide support for production use
- Do NOT take responsibility for misuse
- Strongly recommend purchasing proper licenses for any business use

## Questions and Support

### For License Questions

- Email: <info@localstack.cloud>
- Website: <https://localstack.cloud>
- Licensing: <https://localstack.cloud/pricing>

### For This Fork

This fork is a personal development project. For official LocalStack:

- Official Repo: <https://github.com/localstack/localstack>
- Documentation: <https://docs.localstack.cloud>
- Community: <https://discuss.localstack.cloud>

## Acknowledgments

This fork is based on LocalStack, an amazing project by the LocalStack team and community contributors. This compliance document is intended to:

1. Respect LocalStack's business model
2. Protect users from unintentional license violations
3. Encourage proper licensing for commercial use
4. Support the LocalStack project's sustainability

**When in doubt, reach out to LocalStack or consult with legal counsel.**

---

*Last Updated: October 14, 2025*

*This document does not constitute legal advice. Consult with a qualified attorney for specific legal guidance.*
