package com.anomalywatch.config;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.*;
import org.springframework.context.annotation.*;
import org.springdoc.core.customizers.OpenApiCustomizer;
@Configuration
public class OpenApiConfig {
 @Bean OpenAPI api(){return new OpenAPI().info(new Info().title("Anomaly Watch API").version("1.0.0").description("Human-reviewed behavioural anomaly detection. See the authored contract for parameter details and examples.")).components(new Components().addSecuritySchemes("bearerAuth",new SecurityScheme().type(SecurityScheme.Type.HTTP).scheme("bearer").bearerFormat("JWT"))).addSecurityItem(new SecurityRequirement().addList("bearerAuth"));}
 @Bean OpenApiCustomizer publicLogin(){return api->{if(api.getPaths().get("/api/v1/auth/login")!=null)api.getPaths().get("/api/v1/auth/login").getPost().setSecurity(java.util.List.of());};}
}
