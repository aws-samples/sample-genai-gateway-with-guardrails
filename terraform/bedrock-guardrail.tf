# locals with guardrail configuration info
locals {
  restriction_suffix  = ["high", "medium", "low"]
  ioguardrail_prefix  = "guardrails-gateway"
  piiguardrail_prefix = "piiguardrails-gateway"
  secrets_type        = ["guardrail", "piiguardrail"]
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

# create secrets manager entry for I/O guardrails:

resource "aws_secretsmanager_secret" "gateway_guardrailid_secret" {
  count       = length(local.secrets_type)
  name        = local.secrets_type[count.index]
  description = "This secret has bedrock ${local.secrets_type[count.index]} id for genai gateway"
}

# add secret values based on I/O and pii guardrail type:

resource "aws_secretsmanager_secret_version" "gateway_ioguardrailid_secret_val" {
  secret_id = aws_secretsmanager_secret.gateway_guardrailid_secret[0].id
  secret_string = jsonencode(
    {
      for id in local.ioguardrail_arns : local.restriction_suffix[index(local.ioguardrail_arns, id)] => id
    }
  )
}

resource "aws_secretsmanager_secret_version" "gateway_piiguardrailid_secret_val" {
  secret_id = aws_secretsmanager_secret.gateway_guardrailid_secret[1].id
  secret_string = jsonencode(
    {
      for id in local.piiguardrail_arns : local.restriction_suffix[index(local.piiguardrail_arns, id)] => id
    }
  )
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
