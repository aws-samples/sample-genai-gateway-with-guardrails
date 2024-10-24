# locals with guardrail configuration info
locals {
  restriction_suffix  = ["high", "medium", "low"]
  ioguardrail_prefix  = "guardrails-gateway"
  piiguardrail_prefix = "piiguardrails-gateway"
  parameter_type      = ["guardrail", "piiguardrail"]
}

# create io guardrail with different configuration policies

resource "awscc_bedrock_guardrail" "iogateway_guardrail" {
  count                     = length(local.restriction_suffix)
  name                      = "${local.ioguardrail_prefix}-${local.restriction_suffix[count.index]}"
  blocked_input_messaging   = "Sorry, the content doesn't comply with Responsible AI policies so it cannot be processed!"
  blocked_outputs_messaging = "Sorry, the content doesn't comply with Responsible AI policies so it cannot be processed!"
  description               = "This amazon bedrock guardrail with ${local.restriction_suffix[count.index]} restriction will be used by gateway api to govern the input prompts and model response."
  content_policy_config = {
    filters_config = jsondecode(file("${path.module}/bedrock-guardrails-config/io-conf/contentPolicyConfig_${local.restriction_suffix[count.index]}.json"))
  }

  sensitive_information_policy_config = {
    pii_entities_config = jsondecode(file("${path.module}/bedrock-guardrails-config/output-conf/piiEntitiesConfig_${local.restriction_suffix[count.index]}.json"))
    regexes_config      = jsondecode(file("${path.module}/bedrock-guardrails-config/output-conf/piiRegexConfig_${local.restriction_suffix[count.index]}.json"))
  }
  word_policy_config = {
    managed_word_lists_config = [{
      type = "PROFANITY"
    }]
    words_config = jsondecode(file("${path.module}/bedrock-guardrails-config/io-conf/customWordsConfig_${local.restriction_suffix[count.index]}.json"))
  }

  topic_policy_config = {
    topics_config = jsondecode(file("${path.module}/bedrock-guardrails-config/io-conf/topicsConfig_${local.restriction_suffix[count.index]}.json"))
  }

  contextual_grounding_policy_config = {
    filters_config = jsondecode(file("${path.module}/bedrock-guardrails-config/io-conf/contextualGroundingPolicyConfig_${local.restriction_suffix[count.index]}.json"))
  }

  tags = [{
    key   = "Modified By"
    value = "terraform"
    },
    {
      key   = "Restriction Level"
      value = local.restriction_suffix[count.index]
  }]
}

# create pii guardrail with different configuration policies

resource "awscc_bedrock_guardrail" "piigateway_guardrail" {
  count                     = length(local.restriction_suffix)
  name                      = "${local.piiguardrail_prefix}-${local.restriction_suffix[count.index]}"
  blocked_input_messaging   = "Sorry, the content doesn't comply with Responsible AI policies so it cannot be processed!"
  blocked_outputs_messaging = "Sorry, the content doesn't comply with Responsible AI policies so it cannot be processed!"
  description               = "This amazon bedrock guardrail with ${local.restriction_suffix[count.index]} restriction will be used by gateway api to govern the input prompts and model response containing PII."
  sensitive_information_policy_config = {
    pii_entities_config = jsondecode(file("${path.module}/bedrock-guardrails-config/output-conf/piiEntitiesConfig_${local.restriction_suffix[count.index]}.json"))
    regexes_config      = jsondecode(file("${path.module}/bedrock-guardrails-config/output-conf/piiRegexConfig_${local.restriction_suffix[count.index]}.json"))
  }
  tags = [{
    key   = "Modified By"
    value = "terraform"
    },
    {
      key   = "Restriction Level"
      value = local.restriction_suffix[count.index]
  }]
}

# capture the arns of I/O and pii guardrails created:
locals {
  ioguardrail_arns  = awscc_bedrock_guardrail.iogateway_guardrail[*].id
  piiguardrail_arns = awscc_bedrock_guardrail.piigateway_guardrail[*].id
}

# create ssm parameter store entry for I/O guardrails:

resource "aws_ssm_parameter" "gateway_ioguardrailid_param" {
  count       = length(local.ioguardrail_arns)
  name        = "/app/genai/gateway/${local.parameter_type[0]}-${local.restriction_suffix[count.index]}"
  description = "This parameter has amazon bedrock guardrails id for ${local.parameter_type[0]}-${local.restriction_suffix[count.index]}"
  type        = "String"
  overwrite   = true
  tier        = "Standard"
  value       = local.ioguardrail_arns[count.index]
}

# create ssm parameter store entry for I/O guardrails:

resource "aws_ssm_parameter" "gateway_piiguardrailid_param" {
  count       = length(local.piiguardrail_arns)
  name        = "/app/genai/gateway/${local.parameter_type[1]}-${local.restriction_suffix[count.index]}"
  description = "This parameter has amazon bedrock guardrails id for ${local.parameter_type[1]}-${local.restriction_suffix[count.index]}"
  type        = "String"
  overwrite   = true
  tier        = "Standard"
  value       = local.piiguardrail_arns[count.index]
}

# create pii guardrail version
resource "awscc_bedrock_guardrail_version" "piiguardrail_version" {
  count                = length(local.restriction_suffix)
  description          = "GenAI Gateway Amazon Bedrock Guardrail version for pii restriction type ${local.restriction_suffix[count.index]}"
  guardrail_identifier = local.piiguardrail_arns[count.index]
  depends_on           = [awscc_bedrock_guardrail.piigateway_guardrail]
}

# create io guardrail version
resource "awscc_bedrock_guardrail_version" "ioguardrail_version" {
  count                = length(local.restriction_suffix)
  description          = "GenAI Gateway Amazon Bedrock Guardrail version for restriction type ${local.restriction_suffix[count.index]}"
  guardrail_identifier = local.ioguardrail_arns[count.index]
  depends_on           = [awscc_bedrock_guardrail.iogateway_guardrail]
}
