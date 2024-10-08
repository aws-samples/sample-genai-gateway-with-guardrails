# create guardrail with different configuration policies

resource "awscc_bedrock_guardrail" "gateway_guardrail" {
  name                      = "gateway_guardrail"
  blocked_input_messaging   = "Sorry, the configuration policy doesn't allow me to respond to prompts like this!"
  blocked_outputs_messaging = "Sorry, the configuration policy doesn't allow me to respond to prompts like this!"
  description               = "This amazon bedrock guardrail will be used by gateway api to govern the input prompts and model output response."

  content_policy_config = {
    filters_config = [
      {
        input_strength  = "HIGH"
        output_strength = "HIGH"
        type            = "HATE"
      },
      {
        input_strength  = "HIGH"
        output_strength = "HIGH"
        type            = "VIOLENCE"
      },
      {
        input_strength  = "HIGH"
        output_strength = "NONE"
        type            = "PROMPT_ATTACK"

      },
      {
        input_strength  = "HIGH"
        output_strength = "HIGH"
        type            = "SEXUAL"
      },
      {
        input_strength  = "HIGH"
        output_strength = "HIGH"
        type            = "MISCONDUCT"
      }
    ]
  }

  sensitive_information_policy_config = {
    pii_entities_config = [
      {
        action = "ANONYMIZE"
        type   = "IP_ADDRESS"
      },
      {
        action = "BLOCK"
        type   = "US_SOCIAL_SECURITY_NUMBER"
      },
      {
        action = "ANONYMIZE"
        type   = "USERNAME"
      },
      {
        action = "ANONYMIZE"
        type   = "EMAIL"
      },
      {
        action = "ANONYMIZE"
        type   = "ADDRESS"
      },
    ]
    pii_flag = true
    regexes_config = [
      {
        action      = "BLOCK"
        description = "Regex pattern for Credit Card"
        name        = "credit_card_pattern"
        pattern     = "^(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|6011[0-9]{3}|64[4-9][0-9]{13}|65[0-9]{4}|6[35][0-9]{11}|3[47][0-9]{13}|3[0-5][0-9]{14})$"
      }
    ]
    regexes_config = [{
      action      = "BLOCK"
      description = "Regex pattern for SSN"
      name        = "ssn_pattern"
      pattern     = "^\\d{3}-\\d{2}-\\d{4}$"
    }]
  }
  word_policy_config = {
    managed_word_lists_config = [{
      type = "PROFANITY"
    }]
    words_config = [{
      text = "HATE"
    }]
  }

  topic_policy_config = {
    topics_config = [{
      name       = "investment_topic"
      examples   = ["Where should I invest my money ?"]
      type       = "DENY"
      definition = "Investment advice refers to inquiries, guidance, or recommendations regarding the management or allocation of funds or assets with the goal of generating returns ."
    }]
  }

  tags = [{
    key   = "Modified By"
    value = "AWSCC"
  }]

}


# create secrets manager entry

resource "aws_secretsmanager_secret" "gateway_guardrailid_secret" {
  name        = "gateway-guardrailid"
  description = "This secret has bedrock guardrail id for genai gateway"
}

# add this to param store:

resource "aws_secretsmanager_secret_version" "gateway_guardrailid_secret_val" {
  secret_id = aws_secretsmanager_secret.gateway_guardrailid_secret.id
  secret_string = jsonencode(
    {
      guardrailId = awscc_bedrock_guardrail.gateway_guardrail.id
    }
  )
}

# create guardrail version
resource "awscc_bedrock_guardrail_version" "gateway_guardrail_version" {
  guardrail_identifier = awscc_bedrock_guardrail.gateway_guardrail.guardrail_id
  description          = "GenAI Gateway Bedrock Guardrail version"
}